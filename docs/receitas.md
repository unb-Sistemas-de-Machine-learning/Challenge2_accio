# Receitas: fonte, exploração e carga

## Fonte
Usamos o **RecipeNLG Lite** ([página no Hugging Face](https://huggingface.co/datasets/m3hrdadfi/recipe_nlg_lite)): 7.198 receitas com as colunas `uid`, `name`, `description`, `link`, `ner`, `ingredients` e `steps`. `ingredients` e `ner` são textos separados por vírgula.

O repositório da fonte tem apenas um script de carregamento, que baixa os dados do Google Drive. Por isso `receitas/baixar.py` baixa o arquivo diretamente e confere o SHA-256 declarado por esse script. Os dados ficam em `data/raw/`, fora do Git.

A busca será feita **em inglês**, o idioma da base: não há etapa de tradução das receitas, e o pedido do usuário, em português, precisará ser reescrito em inglês antes da busca. Consideramos traduzir a base para português e descartamos por causa do prazo e do risco de erro de tradução, e porque o re-rank previsto é voltado ao inglês.

## Licença e limitação
O projeto trata o dataset como **somente para pesquisa não comercial**, e isso é uma limitação: o produto não pode ser explorado comercialmente com essa base.

Há uma divergência: o script do RecipeNLG Lite no Hugging Face declara `MIT License`, e os termos do RecipeNLG original não foram conferidos neste trabalho. Mantemos a restrição mais forte. Dos 7.198 links, 5.078 apontam para o Yummly.

## Exploração
O notebook [`exploracao_recipenlg.ipynb`](../src/rag/notebooks/exploracao_recipenlg.ipynb) lista 12 problemas com números. Os que mais afetam o projeto:
- receitas em outros idiomas, principalmente holandês;
- receitas sem ingrediente ou sem modo de preparo;
- vírgula usada para separar itens e também dentro deles;
- número de porções quase sempre ausente;
- não há culinária, categoria nem tempo de preparo.

## Carga
A tabela `receitas` guarda o texto original e os dados de origem ([`001_receitas.sql`](../src/rag/sql/001_receitas.sql)). Colunas de enriquecimento e de busca entram depois, em novos arquivos SQL numerados.

Cada receita é identificada pelo hash do título com o texto original dos ingredientes. A carga usa `ON CONFLICT`, então pode ser repetida: insere o que é novo, atualiza o que mudou e mantém o resto.

Os comandos estão no [README de `src/rag`](../src/rag/README.md).

### Resultado
| | Receitas |
|---|---|
| Lidas | 7.198 |
| Descartadas: em holandês (heurística) | 510 |
| Descartadas: sem ingredientes | 179 |
| Descartadas: sem preparo utilizável | 92 |
| Descartadas: lista de exclusão | 12 |
| **Carregadas** | **6.405** |

Cada receita descartada conta em um só motivo. Em 103 das carregadas, itens vazios ou `none none` foram removidos dos ingredientes. Uma segunda execução resultou em 0 inseridas, 0 atualizadas e 6.405 inalteradas.

O notebook registra a análise inicial, que estimava 774 descartes. O total final é 793 porque as regras mudaram depois dela:
- a detecção de holandês ganhou uma segunda verificação, pela proporção de palavras, para pegar preparos curtos;
- um preparo com link ou aviso só é descartado quando há menos de 150 caracteres antes dele, o que mantém receitas completas que apenas citam um site;
- uma conferência do banco achou 12 receitas que passaram pelas regras (4 em holandês, 3 em alemão, 1 em italiano, 1 spam e 3 sem preparo). Elas estão em [`exclusoes.csv`](../src/rag/receitas/exclusoes.csv).

### Exemplo de consulta
```sql
SELECT count(*) FROM receitas WHERE ner_texto ILIKE '%chicken%';
-- 1150
```
É uma busca por trecho de texto, só para mostrar que os dados são consultáveis por SQL. A busca usada pela aplicação está em [Busca híbrida](#busca-híbrida).

## Padronização dos ingredientes (S2-09)
Cada item da lista vira um objeto com o texto original, a quantidade, a unidade e o nome, gravado na coluna `ingredientes` (JSONB, [`005_ingredientes.sql`](../src/rag/sql/005_ingredientes.sql)). O código está em [`ingredientes.py`](../src/rag/receitas/ingredientes.py).

| Campo | Como sai |
|---|---|
| `quantidade` | número no início do item; aceita frações (`1 1/2`, `½`) e faixas (`2-3` vira a média, 2,5) |
| `unidade` | nome canônico em inglês de uma tabela de 27 unidades com sinônimos (`tbsp`, `T` → `tablespoon`); embalagem com tamanho (`2 (8 oz) cans`) vira o total na unidade de medida (16 `ounce`) |
| `nome` | o nome limpo que o próprio RecipeNLG traz na coluna `ner`, em minúsculas; se o número de nomes não bater com o de itens, fica vazio em vez de arriscar um nome trocado |

Exemplo real: `2.0 package marshmallows` → `{"quantidade": 2.0, "unidade": "package", "nome": "marshmallows"}`.

Cobertura medida nos 66.894 itens das 6.405 receitas:

| Campo preenchido | Itens |
|---|---|
| nome | 100% |
| quantidade | 85,8% |
| unidade | 69,2% |

Item sem unidade nem sempre é erro: `2 eggs` não tem unidade. Item sem quantidade costuma ser `salt to taste`.

**Por que o nome vem da coluna `ner`:** ela já separa o ingrediente das quantidades e dos adjetivos; um parser próprio de nomes daria menos acerto e mais código. É esse nome que a S2-10 vai ligar à tabela de nutrição.

Quando uma receita muda na carga, `enriquecido_em` volta a ficar vazio, e a DAG de enriquecimento (S2-12) a processa de novo.

## DAG `ingestao_receitas` (S2-09)
Arquivo: [`ingestao_receitas.py`](../src/airflow/dags/ingestao_receitas.py). Roda sob demanda (sem agenda) e encadeia quatro tarefas, que só chamam as funções testadas de `src/rag`:

1. `baixar`: baixa o pacote, confere o SHA-256 e extrai o CSV em `data/raw` (fora do Git). Se o pacote já existe com o hash certo, não baixa de novo. Tem 2 novas tentativas, porque depende de rede.
2. `validar`: confere as colunas e falha se menos de 80% das receitas forem válidas, com mensagem que diz o que falta ou os motivos dos descartes ([`validacao.py`](../src/rag/receitas/validacao.py)).
3. `aplicar_esquema`: reaplica os SQL numerados (todos idempotentes).
4. `carregar`: limpa, padroniza e grava com `ON CONFLICT`, e devolve o relatório.

Entre as tarefas passam só o caminho do arquivo e as contagens, não os dados. A DAG grava com o usuário `airflow_receitas` ([Airflow](airflow.md#usuários-do-banco)).

Para rodar: ligar o perfil do Airflow, abrir o painel em `http://localhost:8080`, ativar `ingestao_receitas` e disparar. Pelo terminal:
```bash
docker compose exec airflow-scheduler airflow dags trigger ingestao_receitas
```

### Resultado no Airflow local (04/12)
| | 1ª execução | 2ª execução |
|---|---|---|
| Lidas | 7.198 | 7.198 |
| Descartadas | 793 | 793 |
| Inseridas | 0 | 0 |
| Atualizadas | 6.405 | 0 |
| Inalteradas | 0 | 6.405 |
| Total no banco | 6.405 | 6.405 |

A primeira execução atualizou as 6.405 receitas porque elas ganharam a coluna `ingredientes`. A segunda não mudou nada: a DAG pode ser repetida sem duplicar receitas. Cada execução levou cerca de 20 s.

## Riscos e limitações
- Os filtros são heurísticas calibradas nesta base. A conferência não foi exaustiva: podem restar textos em outros idiomas ou preparos incompletos, e pode haver receita descartada indevidamente.
- A receita `beef and mushroom ragu with spaghetti squash` foi mantida, mas parte do preparo remete a outro lugar.
- A carga não apaga do banco uma receita que uma regra nova passe a descartar. A remoção é manual: o comando [`receitas.obsoletas`](../src/rag/receitas/obsoletas.py) lista as linhas e só apaga com a quantidade confirmada ([passo a passo](../src/rag/README.md#preparar-e-atualizar-as-receitas)).
- A unidade fica vazia em 30,8% dos itens. Parte é correta (`2 eggs`), parte são unidades fora da tabela ou escritas de forma rara. A nutrição (S2-10) precisa tratar o item sem unidade.
- A validação só confere colunas e a proporção de receitas válidas. Um arquivo com o formato certo e conteúdo diferente do esperado passa.
- A tabela foi criada antes das migrações da S1-04 e precisa ser alinhada com elas.

## Embeddings
| Item | Escolha |
|---|---|
| Modelo | `sentence-transformers/all-MiniLM-L6-v2`, com a revisão fixada no código (licença Apache 2.0) |
| Vetor | 384 dimensões, normalizado |
| Texto | título + nomes dos ingredientes (`ner`), sem quantidades |
| Onde fica | coluna `embedding` da tabela `receitas` ([`002_embeddings.sql`](../src/rag/sql/002_embeddings.sql)) |

**Por que este modelo:** é pequeno, roda em CPU e trabalha com o inglês, idioma da base. Era a recomendação inicial; não foi comparado com outros nesta base.

**Por que `ner` em vez do texto completo dos ingredientes:** o modelo lê no máximo 256 tokens. Com os nomes, 3 receitas passam do limite; com o texto completo, 27 (medido antes da lista de exclusão).

Cada vetor guarda uma assinatura do modelo e do texto. Se um deles mudar, a próxima execução refaz só os vetores afetados.

**Execução:** os vetores das 6.406 receitas então carregadas foram gerados em cerca de 77 s em CPU (12 threads), incluindo o carregamento do modelo, com pico de cerca de 0,9 GB de memória. Uma segunda execução não gerou nenhum.

**Limitação:** o modelo não atende bem consultas em português. Num teste rápido, "jantar rápido com frango" trouxe resultados em geral sem relação com o pedido, enquanto consultas em inglês trouxeram títulos coerentes. Isso confirma que o pedido precisa ser reescrito em inglês. A qualidade da busca ainda será medida (S2-13).

## Índices
Definidos em [`003_indices.sql`](../src/rag/sql/003_indices.sql). O conceito de cada técnica está em [banco-de-dados.md](banco-de-dados.md).

| Técnica | Índice | Sobre o quê |
|---|---|---|
| Palavra | GIN em `tsv` | título (peso maior) e nomes dos ingredientes, em inglês; a coluna é gerada pelo banco e acompanha o texto |
| Texto parecido | GIN com `gin_trgm_ops` | título |
| Significado | HNSW com distância de cosseno | `embedding` |

### O que as consultas mostraram
- **Palavra:** `websearch_to_tsquery` exige todos os termos. Para `quick chicken dinner with rice`, isso devolve 1 receita; aceitando qualquer termo, 1.671.
- **Texto parecido:** com o limite padrão de comparação por palavra (0,6), `chiken fried rice` (um erro) encontra `chicken fried rice`, mas `chiken fryed rice` (dois erros, similaridade 0,54) não.

### HNSW comparado com a busca exata
12 consultas em inglês, pedindo 50 resultados, forçando o índice nas linhas "HNSW". A **cobertura** é a fração dos resultados da busca exata que o modo também trouxe. Os filtros usam `tsv` no lugar dos filtros por metadados, que ainda não têm dados.

| Filtro | Modo | Resultados (média) | Cobertura média | Mediana |
|---|---|---|---|---|
| nenhum | exata | 50 | 1,000 | 20,8 ms |
| nenhum | HNSW, `ef_search=40` (padrão) | 40 | 0,800 | 1,3 ms |
| nenhum | HNSW, `ef_search=100` | 50 | 0,985 | 1,6 ms |
| `chicken` (1.177 receitas) | HNSW, `ef_search=40` | 8,2 | 0,163 | 1,1 ms |
| `chicken` | HNSW, `ef_search=100` | 18,5 | 0,370 | 1,6 ms |
| `chicken` | HNSW, 100 + varredura iterativa | 50 | 0,982 | 3,3 ms |
| `tofu` (42 receitas) | HNSW, `ef_search=40` | 0,3 | 0,008 | 0,8 ms |
| `tofu` | HNSW, 100 + varredura iterativa | 42 | 1,000 | 22,5 ms |

- Sem ajuste, o índice nunca passa de 40 resultados, e com filtro perde a maior parte deles; houve consulta sem nenhum.
- Sem forçar nada, o banco **escolheu o HNSW com o filtro `chicken`**, então o problema atinge consultas normais. Com os filtros `tofu` e `saffron`, escolheu filtrar primeiro e comparar exatamente.
- **Para a função de busca:** usar `hnsw.ef_search = 100` e `hnsw.iterative_scan = relaxed_order` na transação. Como esse modo pode devolver resultados levemente fora de ordem, é preciso reordenar por distância antes de numerar o ranking.

Os tempos são do banco, no notebook de desenvolvimento, sem contar o cálculo do vetor da consulta. Com cerca de 6 mil receitas, a busca exata também é viável.

Ao medir pelo `psycopg`, desligue a preparação automática (`prepare_threshold=None`) e confira o plano: numa primeira medição, os modos tiveram resultados idênticos aos da busca exata, e ela foi descartada.

## Busca híbrida
Função `buscar(conexao, consulta, codificar, filtros)` em [`busca.py`](../src/rag/receitas/busca.py).

1. Três listas de até 50 receitas, todas com os mesmos filtros: por palavra, por título parecido e por significado.
2. Fusão por **Reciprocal Rank Fusion**: cada receita soma `1 / (60 + posição)` em cada lista onde aparece. Empates são resolvidos pelo `id`.
3. Devolve as 20 melhores. O re-rank dessas 20 é a etapa S2-13.

A fusão fica em Python ([`fusao.py`](../src/rag/receitas/fusao.py)), o que permite testá-la sem banco. Os valores dos filtros são enviados como parâmetros, nunca concatenados no SQL. As três listas rodam na mesma transação, e os ajustes do banco valem só dentro dela.

### Decisões
- **Palavra:** os termos são combinados com OU; a ordenação (`ts_rank_cd`) favorece quem casa melhor.
- **Título parecido:** limite de similaridade por palavra em **0,5**. Com 0,6 (padrão), `chiken fryed rice` não achava nada; com 0,5, achou 4 receitas de arroz frito com frango. Com 0,4 e 0,3, entraram mais resultados distantes. A escolha usou 8 consultas e não foi medida com um conjunto de avaliação.
- **Significado:** `ef_search = 100`, varredura iterativa e reordenação por distância (ver Índices).
- **Ingredientes:** o filtro compara cada item de `ner` separadamente, então `chicken broth` não casa com os itens `chicken` e `broth`. Aceita plural (`egg` e `eggs`) e não confunde `egg` com `eggplant`.
- **Despensa:** basta um ingrediente em comum. Saber o que falta para cozinhar é outra função (`cruzar_com_despensa`, S2-14).

### Limitações do filtro de ingredientes
- `rice` também casa com itens como `rice vinegar`.
- Itens que a vírgula quebrou continuam quebrados até a padronização (S2-09).
- Os nomes precisam estar em inglês; o vocabulário comum com a despensa em português ainda não foi definido.

## Validação da busca
Notebook: [`validacao_busca.ipynb`](../src/rag/notebooks/validacao_busca.ipynb), com 13 consultas sobre as 6.405 receitas.

### Coerência
Julgamento manual dos cinco primeiros, **feito pelo assistente de IA** usado no desenvolvimento, sem revisão humana. Não substitui o Recall@k e o MRR (S2-13).

| # | Consulta | Pertinentes nos 5 | Observação |
|---|---|---|---|
| 1 | quick chicken dinner with rice | 5 | todas com frango e arroz; "quick" não é garantido (há *slow cooker*) |
| 2 | vegan chocolate dessert | 3 | duas levam leite, creme de leite, sorvete ou manteiga: **não são veganas** |
| 3 | breakfast with eggs and spinach | 5 | |
| 4 | creamy tomato soup | 5 | sopas com tomate; nem todas cremosas pelo título |
| 5 | grilled fish with lemon | 3 | entram abobrinha e frango; só uma é peixe grelhado |
| 6 | mexican food with beans | 5 | |
| 7 | chiken fryed rice (com erros) | 4 | uma só tem caldo de frango |
| 8 | something to warm me up on a cold day | 0 | trouxe bebidas e sobremesas geladas: casou com *cold* |
| 9 | pasta without meat | 1 | **a negação não funciona**: vieram linguiça e porco |
| 10 | low carb dinner | 4 | julgado pelo título, sem dado de carboidrato; entra um brownie |
| 11 | dinner + ingredientes chicken e rice | 5 | filtro respeitado |
| 12 | something to cook tonight + despensa | 5 | filtro respeitado (ao menos um item); não indica o que falta |
| 13 | jantar rápido com frango (português) | 2 | fora do idioma da base; só a lista vetorial respondeu |

Nos pedidos diretos em inglês (1 a 7), 30 de 35 resultados foram pertinentes. A busca **não garante negação, restrição alimentar nem pedidos por intenção**. Isso é um risco para o usuário: um pedido "vegano" ou "sem carne" pode trazer receitas que não atendem. O app não deve apresentar esses resultados como garantidos.

### Tempo de resposta
A issue não define um número. Adotamos como meta menos de 500 ms por busca, com o modelo já carregado. **Atendida.**

| Medida (300 buscas, 15 cenários) | Valor |
|---|---|
| Mediana | 22 ms |
| Percentil 95 | 70 ms |
| Pior tempo | 86 ms |
| Calcular o vetor da consulta (mediana) | cerca de 9 ms |
| Carregar o modelo (uma vez, ao iniciar) | cerca de 5 s |

O cenário mais lento foi o filtro de despensa com 3 itens; com 15 e 30 itens ficou mais rápido. A causa não foi investigada. As medidas são de um notebook com 12 threads, banco local e um usuário por vez; não houve teste de carga nem medição no ambiente de deploy.
