# DAG `qualidade_ocr`: o OCR em uso (S3-06)

A avaliação do OCR ([`ocr-avaliacao.md`](ocr-avaliacao.md)) mede o modelo antes de ele ir para o app. Esta DAG mede **depois**: quanto os usuários precisam corrigir na tela de validação. É o monitoramento do modelo em produção, a parte de MLOps que fecha o ciclo **app → correções → relatório → decisão de retreino**.

## De onde vêm os dados

Ao confirmar uma nota, o serviço de ingestão (`src/api/app/servicos/ingestao.py`, S2-07) compara o que o OCR leu com o que o usuário enviou e grava uma linha em `correcoes` por campo alterado: `descricao`, `quantidade`, `unidade`, `removido` (item que o OCR inventou), `adicionado` (item que o OCR não leu), `data` e `chave_acesso`.

A DAG **só lê** essas tabelas (`notas`, `itens_nota`, `correcoes`), pela conexão `despensa_db` com o usuário `airflow_leitura`, que não pode gravar ([airflow.md](airflow.md#usuários-do-banco)).

## Como funciona

Roda uma vez por dia e analisa o **dia anterior completo, em UTC**, contado pela hora de confirmação da nota. Um disparo manual pelo painel segue a mesma regra: rodar hoje analisa ontem.

```
coletar → calcular_metricas ─┐
        → verificar_qualidade ┴→ gravar_relatorio → verificar_limite
```

| Tarefa | O que faz |
|---|---|
| `coletar` | Cinco consultas só de leitura: notas confirmadas na janela, seus itens e correções, notas repetidas e rascunhos parados |
| `calcular_metricas` | As métricas da tabela abaixo |
| `verificar_qualidade` | Problemas nos dados gravados, sem alerta |
| `gravar_relatorio` | Grava `relatorio_AAAA-MM-DD.json` e `.md` em `relatorios/qualidade_ocr/` (na raiz do repositório, fora do Git) |
| `verificar_limite` | Falha, sem nova tentativa, quando a taxa de itens corrigidos passa do limite |

A DAG só orquestra; a lógica está em [`src/airflow/tarefas/qualidade_ocr.py`](../src/airflow/tarefas/qualidade_ocr.py), em funções testadas sem Airflow e sem banco (`pytest` em `src/airflow`, também na CI).

## Métricas

Universo: notas confirmadas na janela e os itens que o OCR leu nelas.

| Métrica | Como é calculada |
|---|---|
| **Taxa de itens corrigidos** (usada no alerta) | Itens do OCR com pelo menos uma correção em `descricao`, `quantidade`, `unidade` ou `removido`, divididos pelo total de itens do OCR. Um item com duas correções conta uma vez |
| Itens por campo | A mesma conta, separada por campo |
| Itens adicionados | Itens que o usuário incluiu, sobre o total final de itens. Fica fora da taxa do alerta: não é item lido errado, é item não lido |
| Notas 100% corretas | Notas sem nenhuma correção, incluindo `data` e `chave_acesso` |
| Notas por campo | Notas com a `data` ou a `chave_acesso` corrigida |

**Comparação com a avaliação antes da produção:** "notas 100% corretas" corresponde à métrica de mesmo nome da S2-05 (57% da R7 no teste sintético). A daqui é um pouco mais rígida, porque também conta a chave de acesso corrigida, e mede o que o usuário mudou, não a comparação com um gabarito.

## Verificações de qualidade (informativas)

- **Notas repetidas:** notas não descartadas do mesmo usuário com a mesma data e os mesmos itens (`impressao_itens`). A API já impede a mesma chave e a mesma foto por usuário; esta é a checagem aproximada.
- **Notas confirmadas sem data ou sem chave de acesso.**
- **Rascunhos parados há mais de 2 dias:** foto enviada e nunca validada.

## Limite e alerta

| Variável do Airflow | Padrão | Significado |
|---|---|---|
| `qualidade_ocr_limite` | `0.30` | Taxa de itens corrigidos acima da qual se sugere avaliar o retreino |
| `qualidade_ocr_minimo_notas` | `5` | Abaixo disso, o relatório sai como "dados insuficientes" e não há alerta |

Os padrões valem sem criar nada; para mudar, crie a variável em *Admin → Variables*.

**Por que 30%:** no teste sintético, a R7 lê exatamente cerca de 81% dos itens; na validação, 72%. Um erro de 19% a 28% é o esperado hoje. Acima de 30% o modelo está pior que o medido, sinal de que as notas reais diferem do dataset sintético. **Por que o mínimo de 5 notas:** com uma ou duas notas, um item errado já muda a taxa em dezenas de pontos.

Acima do limite, o relatório é gravado primeiro e só depois `verificar_limite` falha, com a mensagem:

> Em 2026-12-04, 43,3% dos itens lidos pelo OCR foram corrigidos (13 de 30, em 6 notas), acima do limite de 30,0%. Avaliar retreino do OCR; detalhes em relatorio_2026-12-04.md.

A execução fica vermelha no painel. O retreino continua manual (Colab ou Kaggle, [`ocr-treino.md`](ocr-treino.md)): a DAG indica, não treina.

## Demonstração

Sem usuários reais, a demonstração usa dados **inventados** pelo script [`src/airflow/scripts/dados_demo_qualidade_ocr.sql`](../src/airflow/scripts/dados_demo_qualidade_ocr.sql): 6 notas confirmadas ontem, com 5 itens cada, uma nota sem chave, um rascunho parado e repetido, um item removido e um adicionado. Ele apaga antes os dados de demonstração anteriores (marcados com `"demo": true` no `json_ocr`) e não toca nos demais.

```bash
docker compose --profile airflow up -d --wait
docker compose exec -T api python -m app.migracoes        # banco novo: cria as tabelas

# cenário abaixo do limite (7 de 30, 23,3%) ou acima (13 de 30, 43,3%)
docker compose exec -T db sh -c 'psql -q -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v cenario=abaixo' \
    < src/airflow/scripts/dados_demo_qualidade_ocr.sql
```

No painel (http://localhost:8080), ative a DAG `qualidade_ocr` e clique em *Trigger*. O relatório aparece em `relatorios/qualidade_ocr/`.

## O que foi testado

Em 05/12/2026, no Windows (Docker Desktop), Airflow 3.4.0:

| Cenário | Tarefas | Relatório |
|---|---|---|
| `abaixo` | todas verdes | "Dentro do limite": 7 de 30 itens corrigidos (23,3%), 3 de 6 notas 100% corretas, repetidas 4 e 7, nota 3 sem chave, rascunho 7 parado |
| `acima` | `verificar_limite` vermelha, as outras verdes | "Acima do limite": 13 de 30 (43,3%), 0 notas 100% corretas; o arquivo do mesmo dia foi sobrescrito |

Também: 26 testes em `src/airflow/tests` (janela, consultas só de leitura, métricas, verificações, relatório, regravação no mesmo dia e alerta) e a importação da DAG na imagem do Airflow, como na CI. As consultas foram conferidas num Postgres com a migração real da API.

Depois da migração 003 (contas por usuário), a checagem de repetidas passou a agrupar também por `usuario_id`, e o script de demonstração grava as notas na conta inicial (`00000000-0000-0000-0000-000000000001`). Os dois cenários foram repetidos em 08/12/2026 com as migrações 001 a 003 e deram os mesmos números da tabela acima.

## Limitações

- **Sem dados reais:** os números acima são de dados inventados. As métricas só têm valor depois que o app estiver em uso.
- **Não diferencia o tipo de erro do OCR** além do campo (por exemplo, abreviação ou letra trocada); para isso, comparar `valor_ocr` e `valor_usuario` seria o próximo passo.
- **O alerta é a execução vermelha no painel.** Não há e-mail nem mensagem: o Airflow roda local, fora da nuvem.
- **Correção não é erro garantido:** o usuário pode mudar uma descrição certa para o nome que prefere. A taxa é um limite superior do erro do OCR.
- **Janela em UTC:** um dia de uso em Brasília (UTC−3) cai em dois relatórios.
