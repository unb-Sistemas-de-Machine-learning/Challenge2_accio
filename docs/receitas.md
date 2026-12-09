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

### Ingrediente cortado pela vírgula (07/12)

A fonte separa os ingredientes por vírgula, que também aparece dentro de um deles: em `4.0 boneless, skinless chicken breast halves`, a quantidade ficava presa em `boneless` e o frango ficava sem quantidade, **fora do cálculo nutricional, sem aviso**. O problema apareceu num teste do chat: um prato com 4 metades de peito de frango saía com 1,9 g de proteína por porção.

A padronização agora junta o pedaço seguinte quando o anterior termina num adjetivo de uma lista fixa (`boneless`, `skinless`, `large`, `ripe` e outros) e o seguinte não tem quantidade própria. São **146 das 7.198 receitas** do arquivo, quase todas de carne e frango. O nome usado no mapa de ingredientes é o do último pedaço, que já estava em cache. Para aplicar num banco carregado: `python -m receitas.carga` e depois `python -m receitas.nutricao`.

Limitação: a lista de adjetivos é fechada; outros cortes pela vírgula podem restar.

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
3. Devolve as 20 melhores. O agente de Receitas passa essas 20 pelo re-rank (cross-encoder) e fica com 5. Medição em [`avaliacao-busca.md`](avaliacao-busca.md).

A fusão fica em Python ([`fusao.py`](../src/rag/receitas/fusao.py)), o que permite testá-la sem banco. Os valores dos filtros são enviados como parâmetros, nunca concatenados no SQL. As três listas rodam na mesma transação, e os ajustes do banco valem só dentro dela.

### Decisões
- **Palavra:** os termos são combinados com OU; a ordenação (`ts_rank_cd`) favorece quem casa melhor.
- **Título parecido:** limite de similaridade por palavra em **0,5**. Com 0,6 (padrão), `chiken fryed rice` não achava nada; com 0,5, achou 4 receitas de arroz frito com frango. Com 0,4 e 0,3, entraram mais resultados distantes. A escolha usou 8 consultas e não foi medida com um conjunto de avaliação.
- **Significado:** `ef_search = 100`, varredura iterativa e reordenação por distância (ver Índices).
- **Ingredientes:** o filtro compara cada item de `ner` separadamente, então `chicken broth` não casa com os itens `chicken` e `broth`. Aceita plural (`egg` e `eggs`) e não confunde `egg` com `eggplant`.
- **Despensa:** basta um ingrediente em comum. Saber o que falta para cozinhar é outra função (`cruzar_com_despensa`, S2-14).

### Limitações do filtro de ingredientes
- `rice` também casa com itens como `rice vinegar`.
- Itens que a vírgula quebrou continuam quebrados em `ner_texto`, usado pelo filtro e pelo cruzamento com a despensa (`boneless` aparece como se fosse um ingrediente). A coluna `ingredientes`, usada na nutrição, é reagrupada (ver Padronização).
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

## Nutrição (S2-10)
Cada receita ganha calorias, proteína, gordura, carboidrato e açúcar, calculados a partir dos ingredientes padronizados (S2-09) e de uma tabela brasileira de composição de alimentos.

### Fonte: TACO, não TBCA
| | |
|---|---|
| Tabela | TACO, 4ª edição revisada e ampliada (NEPA/Unicamp, 2011), 597 alimentos, valores por 100 g |
| Arquivos usados | CSV do projeto [raulfdm/taco-api](https://github.com/raulfdm/taco-api) (licença MIT), gerados a partir da planilha oficial do NEPA; fixados no commit `06e466a` e conferidos por SHA-256 ([`taco.py`](../src/rag/receitas/taco.py)) |
| Licença | a publicação permite reprodução total ou parcial, desde que citada a fonte |
| Tratamento do original | `Tr` (traço) virou 0; `NA` e `*` (em reavaliação) viraram vazio |

**Por que a TACO (decisão do Yan, 04/12):** a TBCA (USP) só tem consulta pelo site, sem arquivo para baixar; raspar o site não cabia no prazo. A TACO tem planilha pública e é a tabela brasileira mais citada. **Limitação:** a TACO não tem açúcar, e 6 alimentos não têm calorias (entre eles o leite integral).

### Como funciona
1. **Tabela no banco:** `alimentos_nutricao`, carga idempotente ([`006_nutricao.sql`](../src/rag/sql/006_nutricao.sql)).
2. **Açúcar e lacunas:** o LLM (DeepSeek, em lote) estima o açúcar por 100 g de cada alimento da TACO e preenche só os nutrientes que a TACO deixa vazios. O que a TACO tem nunca é sobrescrito. Quando são as calorias que vêm do LLM, o alimento fica marcado (`kcal_estimada`).
3. **Mapa de ingredientes** (`mapa_ingredientes`, [`nutricao_llm.py`](../src/rag/receitas/nutricao_llm.py)): cada nome em inglês é mapeado **uma vez** para um alimento da TACO, em lotes de 40 nomes com 8 chamadas em paralelo. O LLM recebe a lista dos 597 alimentos e devolve, para cada nome, o alimento, o peso de 1 xícara (240 ml) e o peso de 1 unidade. Sem alimento equivalente na TACO, ele estima os nutrientes por 100 g. A tabela é o cache: rodar de novo só pergunta o que falta.
4. **Cálculo por receita** ([`nutricao.py`](../src/rag/receitas/nutricao.py)): quantidade e unidade viram gramas (massa por tabela fixa; volume pelo peso da xícara; contagem pelo peso da unidade). A soma vai para `nutricao_total`. O valor **por porção** (as colunas `kcal`, `gordura_g` etc., que os filtros e o contrato usam) é o total dividido por `porcoes`, que vem da S2-11.
5. **Marca de estimativa:** `nutricao_estimada` fica verdadeira quando mais de 10% das calorias da receita vêm de estimativas do LLM, ou quando um item com quantidade não pôde ser convertido em gramas.

**Por que um LLM em lote e não um agente:** é uma tarefa de dados repetitiva, com entrada e saída fixas; um agente só aumentaria custo e variação. O modo JSON do DeepSeek garante resposta interpretável; as respostas são casadas pela posição do ingrediente no lote (e não pelo nome repetido, que o modelo às vezes "limpa"), e números fora de faixa (kcal acima de 900 por 100 g, pesos acima de 5 kg) são descartados.

### Resultado (05/12)
| Medida | Valor |
|---|---|
| Nomes de ingredientes distintos | 10.450 (2 sem letras foram ignorados) |
| Nomes com alimento da TACO | 7.089 (67,8%) |
| Ocorrências nas receitas com alimento da TACO | 71,9% dos 66.892 itens |
| Nomes com os dois pesos preenchidos | 99,5% |
| Receitas com nutrição total | 6.405 |
| Receitas marcadas como estimativa | 2.252 (35%) |
| Mediana de calorias por receita inteira | 1.646 kcal |
| Tempo do mapa completo | 180 s; açúcar dos 597 alimentos em 10 s |

Os nomes sem correspondência são sobretudo temperos, água e condimentos (`black pepper`, `vanilla extract`, `cumin`, `baking soda`), que a TACO não tem e que pesam pouco nas calorias. As receitas marcadas como estimativa vêm de ingredientes calóricos ausentes da TACO (cream cheese, lula, tortilhas, vinho) e do leite, cujas calorias a TACO não traz.

Para rodar fora do Airflow (precisa de `LLM_API_KEY` no ambiente):
```bash
python -m receitas.taco                 # baixa e carrega a TACO
```
O mapa e o cálculo são tarefas da [DAG `enriquecimento_receitas`](#dag-enriquecimento_receitas-s2-12).

### Acurácia conferida à mão
Amostra de 50 ingredientes sorteada **por ocorrência** nas receitas (ingredientes frequentes pesam mais), de forma determinística: [`amostra_mapa_taco.csv`](../src/rag/avaliacao/amostra_mapa_taco.csv). Para cada linha, quem confere marca se o alimento está certo e se os pesos são plausíveis; `python -m receitas.amostra_mapa acuracia` calcula a taxa.

Resultado da conferência (06/12):

| Critério | Acertos | Acurácia | Intervalo de 95% (Wilson) |
|---|---|---|---|
| Alimento da TACO correto | 48 de 50 | 96% | 86,5% a 98,9% |
| Pesos (xícara e unidade) plausíveis | 49 de 50 | 98% | 89,5% a 99,6% |

Os erros foram `pepper` (pimentão no lugar de pimenta-do-reino), `sun dried tomatoes` (tomate cru no lugar de tomate seco) e o peso de `olive oil spray`. Com 50 itens o intervalo ainda é largo: a acurácia real pode ficar perto de 87%. Os itens que o LLM estimou (sem correspondência na TACO) foram contados como corretos quando o valor estimado era plausível.

### Riscos e limitações
- O mapa e os pesos são decisões de um LLM. Erros vistos na amostra: `pepper` mapeado para pimentão (nas receitas americanas costuma ser pimenta-do-reino), `sun dried tomatoes` para tomate cru (calorias muito menores), `olive oil spray` com 216 g por unidade.
- O açúcar é sempre estimado pelo LLM, inclusive para alimentos da TACO.
- 65 receitas somam 0 kcal (todos os itens sem quantidade ou sem correspondência) e 142 passam de 10.000 kcal (receitas de rendimento grande ou conversões erradas, como óleo para fritura contado inteiro). A DAG `enriquecimento_receitas` esvazia o valor por porção fora de 20 a 1.500 kcal ([checagem de faixa](#dag-enriquecimento_receitas-s2-12)).
- A coluna `ner` do RecipeNLG às vezes traz pedaços do texto em vez do ingrediente (`boneless`, `medium`), que não têm nutrição confiável.
- As colunas por porção dependem das porções estimadas pelo LLM na S2-11; uma porção errada distorce as calorias por porção mesmo com o total certo.

## Classificação: culinária, categoria, tempo e porções (S2-11)
Cada receita ganha quatro campos que os filtros da busca e o perfil prático usam: culinária, categoria da refeição, tempo de preparo em minutos e número de porções. As porções não estavam na issue, mas entraram aqui porque o RecipeNLG não informa o rendimento, e sem elas não existe valor nutricional **por porção** (seção anterior).

### Como funciona
1. **LLM em lote** ([`classificacao.py`](../src/rag/receitas/classificacao.py)): lotes de 20 receitas, 8 chamadas em paralelo. Para cada receita o modelo recebe o título, os ingredientes e os primeiros 600 caracteres das instruções.
2. **Valores fechados, em inglês** (é assim que a tool `buscar_receitas` dos agentes envia os filtros):
   - culinária: `american`, `italian`, `mexican`, `asian`, `brazilian`, `french`, `mediterranean`, `indian`, `other`;
   - categoria: `breakfast`, `lunch`, `snack`, `dinner`, `dessert`.

   Resposta fora da lista é descartada, assim como tempo fora de 1 a 1.440 minutos e porções fora de 1 a 50.
3. **Tempo de preparo** conta preparo e cozimento (inclusive forno e panela lenta), mas **não** as esperas: geladeira, freezer, marinada, descanso, demolho e fermentação. Para o perfil prático, uma receita que fica a noite na geladeira não é uma receita de 8 horas de trabalho.
4. **Cache por receita** (`classificacao_receitas`, [`009_classificacao.sql`](../src/rag/sql/009_classificacao.sql)): a chave é o `hash` da receita (título e ingredientes). Rodar de novo só pergunta ao LLM as receitas novas ou alteradas, e recarregar a tabela `receitas` não paga o LLM de novo: os valores são copiados do cache.
5. Depois de classificar, a nutrição é recalculada para preencher as colunas por porção.

**Por que só LLM, sem regras (decisão do Yan, 02/12):** regras por palavra-chave no título não resolvem culinária nem tempo (o tempo está escrito no meio das instruções, em formatos variados), e o custo do LLM em lote é de centavos. Como na nutrição, é uma chamada em lote, não um agente.

### Resultado (06/12)
| Medida | Valor |
|---|---|
| Receitas classificadas | 6.405, sem falha de resposta |
| Preenchidas | culinária 6.402, categoria 6.401, tempo 6.404, porções 6.405 |
| Receitas com calorias por porção | 6.405 (antes, 0) |
| Mediana | 30 min, 4 porções, 326 kcal por porção |
| Tempo da execução completa | 108 s |

| Culinária | Receitas | | Categoria | Receitas |
|---|---|---|---|---|
| american | 3.069 (48%) | | dinner | 3.372 (53%) |
| asian | 701 | | snack | 1.003 |
| mediterranean | 681 | | dessert | 936 |
| italian | 611 | | lunch | 655 |
| other | 600 | | breakfast | 435 |
| mexican | 446 | | | |
| french | 192 | | | |
| indian | 93 | | | |
| brazilian | 9 | | | |

Para rodar fora do Airflow, dentro de `src/rag` (precisa de `LLM_API_KEY` e `DATABASE_URL`):
```bash
python -m receitas.classificacao        # classifica o que falta e recalcula a nutrição
python -m receitas.classificacao 40     # só 40 receitas, para testar
```

### Acurácia conferida à mão
Amostra de 30 receitas sorteada de forma determinística (`md5` do hash): [`amostra_classificacao.csv`](../src/rag/avaliacao/amostra_classificacao.csv). `python -m receitas.amostra_classificacao acuracia` calcula a taxa por critério.

| Critério | Acertos | Acurácia | Intervalo de 95% (Wilson) |
|---|---|---|---|
| Culinária correta | 30 de 30 | 100% | 88,6% a 100% |
| Categoria correta | 29 de 30 | 96,7% | 83,3% a 99,4% |
| Tempo plausível | 30 de 30 | 100% | 88,6% a 100% |
| Porções plausíveis | 29 de 30 | 96,7% | 83,3% a 99,4% |

O erro foi `passover french toast`, classificada como sobremesa e com 12 porções. Culinária aceita casos discutíveis quando nenhuma opção da lista é claramente melhor (arroz integral como `asian`, palitos de abobrinha como `american`). Com 30 receitas o intervalo é largo: a acurácia real pode ficar perto de 83% a 89%.

Na primeira rodada o tempo incluía as esperas: um sanduíche que passa a noite na geladeira saiu com 480 minutos. A regra mudou, tudo foi reclassificado, e 521 receitas perderam uma hora ou mais.

### Estabilidade entre execuções
Comparando a primeira e a segunda rodada (antes de fixar a temperatura), mesmo as colunas cuja regra não mudou variaram:

| Coluna | Concordância entre as duas rodadas |
|---|---|
| Culinária | 90,1% |
| Categoria | 93,6% |
| Porções | 80,2% |

Ou seja, cerca de 1 em cada 10 receitas tem culinária ambígua para o modelo. Para as próximas execuções a temperatura do LLM foi fixada em 0 ([`llm.py`](../src/rag/receitas/llm.py)), o que reduz essa variação, mas não a elimina na API do DeepSeek.

### Riscos e limitações
- **Culinária brasileira quase ausente:** 9 receitas. O acervo é de sites americanos (RecipeNLG); o filtro `brazilian` quase nunca devolve resultado. Uma fonte brasileira de receitas seria trabalho futuro.
- Quase metade das receitas é `american`, que mistura comida caseira americana com receitas genéricas (arroz, legumes assados).
- A categoria é a refeição mais provável, não a única: um prato servido no almoço ou no jantar recebe só uma delas, e o filtro `lunch` pode esconder receitas marcadas como `dinner`.
- Porções são estimadas quando a receita não informa; é a coluna menos estável (80% de concordância) e afeta as calorias por porção. Antes da checagem de faixa, 183 receitas passavam de 1.500 kcal por porção e 128 ficavam abaixo de 20; a DAG `enriquecimento_receitas` esvazia o valor por porção delas.

## DAG `enriquecimento_receitas` (S2-12)
Arquivo: [`enriquecimento_receitas.py`](../src/airflow/dags/enriquecimento_receitas.py). Encadeia no Airflow tudo o que transforma uma receita carregada em uma receita pronta para a busca e para os agentes: nutrição, classificação, embeddings e uma verificação de qualidade no fim. Como na DAG 1, as tarefas só chamam funções testadas de `src/rag`.

### Quando roda
A tarefa `carregar` da `ingestao_receitas` publica o **Asset** `receitas` ([`ativos.py`](../src/airflow/tarefas/ativos.py)), e a `enriquecimento_receitas` tem esse Asset como agenda: roda sozinha sempre que a ingestão termina. O painel do Airflow mostra as duas DAGs ligadas pelo Asset. Também pode ser disparada à mão:
```bash
docker compose exec airflow-scheduler airflow dags trigger enriquecimento_receitas
```

### Tarefas
```
aplicar_esquema ─┬─ carregar_taco ─┬─ estimar_acucar ──────┐
                 │                 └─ mapear_ingredientes ─┤
                 ├─ classificar ───────────────────────────┴─ calcular_nutricao ─┐
                 └─ gerar_embeddings ────────────────────────────────────────────┴─ verificar ─ marcar_enriquecidas
```

| Tarefa | O que faz | Processa |
|---|---|---|
| `aplicar_esquema` | reaplica os SQL numerados (idempotentes) | — |
| `carregar_taco` | baixa a TACO (hash conferido) e grava com `ON CONFLICT` | 597 alimentos, sem LLM |
| `estimar_acucar` | LLM estima açúcar e lacunas por alimento | só alimentos sem açúcar |
| `mapear_ingredientes` | LLM mapeia ingrediente → TACO e pesos | só nomes fora do cache |
| `classificar` | LLM classifica culinária, categoria, tempo e porções | só receitas fora do cache (por `hash`) |
| `calcular_nutricao` | soma a nutrição e divide pelas porções, com checagem de faixa | todas (cerca de 6 s, sem LLM) |
| `gerar_embeddings` | MiniLM em CPU | só receitas sem vetor ou com texto alterado |
| `verificar` | confere preenchimento e faixa; **falha a DAG** se algo estiver fora | todas |
| `marcar_enriquecidas` | grava `enriquecido_em` nas receitas completas | só as pendentes |

As tarefas que dependem de rede (TACO e LLM) têm 2 novas tentativas. A classificação e os embeddings correm em paralelo com a nutrição.

**Por que tudo incremental:** cada etapa com custo (LLM ou modelo) consulta o próprio cache antes de trabalhar, então repetir a DAG não paga o LLM de novo. A nutrição é recalculada inteira porque é barata e porque um mapa novo de ingrediente pode mudar receitas antigas.

**Custo medido (07/12):** o mapeamento dos ingredientes e a classificação das receitas num banco novo custaram **US$ 0,74** na DeepSeek, segundo o painel da conta. Fica fora desse valor a estimativa de açúcar dos 597 alimentos, feita antes com outra chave. Com saldo baixo, a DeepSeek limita a 5 chamadas simultâneas; `LLM_CHAMADAS_EM_PARALELO` ajusta o paralelismo.

### Checagem de faixa por porção
Calorias por porção fora de **20 a 1.500 kcal** quase sempre indicam erro de porções ou de conversão (uma ave inteira contada pela unidade, óleo de fritura contado inteiro). Nesses casos as colunas por porção (`kcal`, `gordura_g`, `acucar_g`, ...) ficam **vazias**: a receita continua na busca, mas sai dos filtros de nutrição, e o perfil nutrição nunca mostra um número absurdo. O total (`nutricao_total`) é mantido. Decisão do Yan, 06/12.

### Verificação de qualidade
A tarefa `verificar` ([`enriquecimento.py`](../src/rag/receitas/enriquecimento.py)) falha a DAG, e nada é marcado como enriquecido, se houver:
- receita sem nutrição total ou sem embedding;
- valor por porção fora da faixa (não deveria acontecer depois da checagem);
- mais de 1% das receitas sem classificação completa;
- menos de 90% das receitas com calorias por porção.

### Resultado no Airflow local (06/12)
| | 1ª execução (disparada pela ingestão) | 2ª execução (5 receitas novas simuladas) |
|---|---|---|
| Receitas classificadas pelo LLM | 0 (tudo no cache) | 5 |
| Nomes mapeados pelo LLM | 0 | 0 |
| Embeddings gerados | 0 | 5 |
| Receitas com kcal por porção | 6.094 (95,1%) | 6.093 |
| Valor por porção esvaziado (fora da faixa) | 311 (4,9%) | 312 |
| Receitas sem classificação completa | 8 (0,1%) | 8 |
| Receitas marcadas como enriquecidas | 6.405 | 5 |
| Duração | 17 s | 24 s |

Na 2ª execução, a classificação e o embedding de 5 receitas foram retirados do banco para simular receitas novas. Só elas foram para o LLM e para o modelo, a partir do container do Airflow.

A busca híbrida usa as colunas novas como filtros. Exemplo no container, com o modelo já carregado:

| Consulta | Filtros | Primeiros resultados |
|---|---|---|
| `pasta with chicken` | `italian`, até 30 min, até 500 kcal | pasta with italian chicken sausage (30 min, 423 kcal); italian pasta salad with grilled chicken (30 min, 490 kcal) |
| `chocolate cake` | `dessert`, até 300 kcal | super chocolate cake (204 kcal); homemade skinny chocolate cake (269 kcal) |
| `chicken curry` | `indian` | chicken curry with coconut milk; wok madras chicken curry |

Cada busca levou de 0,02 a 0,05 s.

### Imagem do Airflow
Os embeddings exigem `torch` e `sentence-transformers` dentro da imagem do Airflow. O `torch` é a versão só de CPU (índice `download.pytorch.org/whl/cpu`), que somou cerca de 1,1 GB à imagem (4,6 GB no total, dos quais 3 GB são a imagem base). O modelo fica num volume (`airflow-hf-cache`) e não é baixado a cada execução.

### Riscos e limitações
- Uma receita com porções erradas, mas dentro da faixa, passa: `kit kat chocolate cake` aparece com 37 kcal por porção.
- A faixa de 20 a 1.500 kcal foi escolhida olhando a distribuição desta base, não vem de uma referência nutricional.
- A DAG roda a cada carga, mesmo quando a ingestão não mudou nada; nesse caso só a nutrição e a verificação trabalham (cerca de 17 s).
- A CI importa a DAG, mas não a executa: a execução foi validada no Airflow local.
