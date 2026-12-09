# rag

Camada de **dados de receitas e busca**: onde as receitas são carregadas, enriquecidas e buscadas.

**Já existe:** carga, embeddings, índices e busca híbrida com RRF. **Também:** conjunto de consultas de avaliação em `avaliacao/consultas.json` ([doc](../../docs/avaliacao-conjuntos.md)). **Também:** padronização de ingredientes, nutrição pela TACO, classificação e re-rank.

## O que esta camada cobre
- **Carga do RecipeNLG Lite** no PostgreSQL (issue S1-06).
- **Padronização de ingredientes.**
- **Enriquecimento nutricional** com a **TACO (Unicamp)**, no lugar da TBCA, que não tem arquivo para baixar. Ingredientes em inglês são mapeados uma vez para um alimento da TACO, com cache. Sem correspondência confiável, o LLM estima e o valor fica marcado como **estimativa**.
- **Classificação** de culinária, categoria da refeição, tempo de preparo e porções.
- **Embeddings e índices.**
- **Busca híbrida** com **Reciprocal Rank Fusion (RRF)** e **re-rank**.
- Conjunto de avaliação da busca.

## Busca
1. Lexical: `tsvector` e `pg_trgm`.
2. Vetorial: `pgvector`.
3. Fusão das listas com RRF.
4. Re-rank com **cross-encoder** (MiniLM): cerca de 20 candidatos para 5.

Tudo em **um único PostgreSQL**.

## Ferramentas
- PostgreSQL com pgvector, tsvector e pg_trgm.
- Modelo de embeddings e cross-encoder MiniLM (sentence-transformers).
- pandas para exploração dos dados.
- pytest.

## Métricas
**Recall@k** e **MRR**, comparando vetorial puro, híbrido e híbrido com re-rank: `python -m receitas.avaliacao_busca` (resultado e conclusões em [`docs/avaliacao-busca.md`](../../docs/avaliacao-busca.md)).

## Licença e limitação
O RecipeNLG Lite é em inglês e tem licença **só não comercial**. Isso é registrado como limitação no Docs.

## Frente
Engenharia de Dados (Yan). As funções daqui são chamadas pelas DAGs de `src/airflow`.

## Preparar e atualizar as receitas
Siga a ordem. Os passos podem ser repetidos.

### O que é automático
| Tarefa | Como acontece |
|---|---|
| Limpar ingredientes e descartar receitas inválidas | dentro da carga (passo 3), que é executada à mão |
| Não duplicar receitas | dentro da carga, pelo `hash` |
| Atualizar a busca por palavra (`tsv`) | o banco faz quando o texto muda |
| Gerar embeddings novos ou desatualizados | à mão (passo 4) |
| Remover linhas que a carga deixou de incluir | à mão, depois de conferir a lista (passo 6) |

A DAG [`ingestao_receitas`](../airflow/dags/ingestao_receitas.py) executa o download, a validação, o esquema e a carga ([detalhes](../../docs/receitas.md#dag-ingestao_receitas-s2-09)). Os comandos abaixo continuam valendo para rodar sem o Airflow; embeddings e remoção de obsoletas ainda são manuais.

### 1. Ambiente
Na raiz do repositório, com o `.env` preenchido, suba o banco e defina a conexão **sem exibir a senha**:
```bash
docker compose up -d --wait db
set -a; . ./.env; set +a
export DATABASE_URL="postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@127.0.0.1:${POSTGRES_HOST_PORT:-5432}/${POSTGRES_DB}"
cd src/rag
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements-embeddings.txt
```
Sem o `python3.11` instalado, o [uv](https://docs.astral.sh/uv/) cria o ambiente: troque a linha do `venv` por `uv venv --seed --python 3.11 && source .venv/bin/activate`.

Se a senha tiver caracteres como `@`, `:`, `/` ou `#`, eles precisam ser codificados na URL. A instalação inclui o PyTorch só para CPU. Os próximos passos rodam em `src/rag`, no mesmo terminal.

### 2. Baixar os dados
```bash
python -m receitas.baixar
```
O arquivo é conferido pelo hash e gravado em `data/raw/`, fora do Git.

### 3. Carregar
```bash
python -m receitas.carga
```
A carga cria o que faltar no esquema (tabela, colunas e índices), pode ser repetida sem duplicar e imprime um relatório. Uma receita é identificada pelo hash do título com o texto original dos ingredientes.

| Descarte | Regra | Receitas |
|---|---|---|
| `na_lista_de_exclusao` | `uid` listado em `receitas/exclusoes.csv`, com o motivo: outro idioma, spam ou preparo ausente, achados em conferência | 12 |
| `sem_ingredientes` | não sobra ingrediente depois de remover itens vazios e `none none` | 179 |
| `sem_preparo` | há link ou aviso e menos de 150 caracteres de texto antes dele | 92 |
| `em_holandes` | heurística por palavras comuns do holandês | 510 |

Cada receita conta em um só motivo, o primeiro nesta ordem. De 7.198 lidas, 6.405 são carregadas. Nas receitas mantidas, itens vazios e `none none` são removidos de `ingredientes_texto` e `ner_texto`.

Limitações: as regras são heurísticas; a conferência não foi exaustiva e ainda pode haver textos em outros idiomas ou preparos incompletos.

**Confira no relatório:** numa carga nova da base atual, 7.198 lidas, 793 descartadas e 6.405 inseridas. Ao repetir, 0 inseridas, 0 atualizadas e 6.405 inalteradas.

### 4. Gerar os embeddings
```bash
python -m receitas.embeddings
```
Só gera o que falta: receitas sem vetor ou cujo título, nomes de ingredientes ou modelo mudaram. Na primeira execução, o modelo é baixado do Hugging Face. **Rode depois de toda carga que insira ou altere receitas.**

### 5. Conferir
```bash
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT count(*) AS receitas, count(embedding) AS com_vetor FROM receitas"'
python -m receitas.busca "chicken dinner"
```
As duas contagens devem ser iguais, e a busca deve listar receitas.

### 6. Linhas antigas
A carga **não apaga** do banco uma receita que passe a ser descartada. Para listar as linhas que a carga atual não incluiria (**não apaga nada**):
```bash
python -m receitas.obsoletas
```
Cada linha mostra o `id`, o motivo e o título. `nao_esta_no_arquivo` indica uma receita cujo título e ingredientes não estão no arquivo usado. Só são consideradas as receitas da fonte `recipenlg_lite`.

**Revise a lista**, porque as regras podem errar. Confira também se o código e o arquivo são os mais recentes: com uma versão antiga, receitas válidas podem aparecer como obsoletas. Para apagar, informe a quantidade que apareceu (troque `N`):
```bash
python -m receitas.obsoletas --apagar N
```
Se a quantidade não conferir, nada é apagado. A exclusão não pode ser desfeita; para recuperar uma receita, ela precisa voltar a passar na carga e ter o embedding gerado de novo, com outro `id`.

### 7. Nutrição (TACO)
Precisa de `LLM_API_KEY` no ambiente. Baixa e carrega a TACO; depois estima o açúcar, mapeia os ingredientes para a TACO e calcula a nutrição de cada receita:
```bash
python -m receitas.taco
python -m receitas.nutricao
```
O mapa fica em cache na tabela `mapa_ingredientes`: rodar de novo só pergunta ao LLM os nomes novos. As tarefas em lote fazem 8 chamadas simultâneas; com erro 429 (a DeepSeek limita a concorrência quando o saldo está baixo), reduza com `LLM_CHAMADAS_EM_PARALELO=4`. Para conferir a acurácia, gere a amostra (`python -m receitas.amostra_mapa`), preencha `sim` ou `nao` nas colunas de conferência e rode `python -m receitas.amostra_mapa acuracia`. Detalhes em [Receitas](../../docs/receitas.md#nutrição-s2-10).

### 8. Classificação (culinária, categoria, tempo e porções)
Precisa de `LLM_API_KEY` no ambiente. Classifica as receitas que ainda não estão no cache (`classificacao_receitas`) e recalcula a nutrição, que precisa das porções para o valor por porção:
```bash
python -m receitas.classificacao
python -m receitas.amostra_classificacao            # sorteia 30 receitas para conferir
python -m receitas.amostra_classificacao acuracia   # depois de preencher sim ou nao
```
Detalhes em [Receitas](../../docs/receitas.md#classificação-culinária-categoria-tempo-e-porções-s2-11).

## Outras tarefas
### Explorar os dados
Dentro de `src/rag`, com os dados baixados:
```bash
pip install -r requirements-notebook.txt
PYTHONPATH="$PWD" jupyter lab notebooks/exploracao_recipenlg.ipynb
```
A lista de problemas dos dados está no fim do notebook.

### Aplicar só o esquema
Opcional, porque a carga já faz isso. Na raiz do repositório:
```bash
cat src/rag/sql/*.sql | docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```
O SQL pode ser reaplicado sem apagar dados. Ele **não altera** uma tabela `receitas` que já exista com outro formato: mudanças entram em novos arquivos numerados em `sql/`. Esta tabela foi criada antes das migrações da S1-04 e precisa ser alinhada com elas.

### Testes
```bash
pip install -r requirements-dev.txt
ruff check . && ruff format --check . && pytest
```
Sem `TEST_DATABASE_URL`, os testes de banco são pulados. Para rodá-los, aponte essa variável para um PostgreSQL **de teste**. Eles criam e apagam o esquema `teste_rag`.

### Buscar receitas
```python
from receitas.busca import buscar
from receitas.embeddings import carregar_codificador
from receitas.filtros import Filtros

codificar = carregar_codificador()  # carregar uma vez e reaproveitar
candidatas = buscar(
    conexao, "chicken dinner", codificar, Filtros(ingredientes=("rice",))
)
```
Pela linha de comando, com `DATABASE_URL` definida: `python -m receitas.busca "chicken dinner"`.

`buscar` devolve até 20 candidatas, cada uma com os dados da receita, a pontuação e a posição em cada lista. **A consulta deve estar em inglês.**

| Filtro | Efeito |
|---|---|
| `culinaria`, `categoria` | valor igual, sem diferenciar maiúsculas |
| `tempo_max`, `kcal_max`, `gordura_max`, `acucar_max` | valor menor ou igual |
| `ingredientes` | a receita tem **todos** (nomes em inglês) |
| `despensa` | a receita tem **ao menos um** |

Filtros diferentes se acumulam. Receita sem o dado não passa no filtro. Culinária e categoria aceitam só os valores da [classificação](../../docs/receitas.md#classificação-culinária-categoria-tempo-e-porções-s2-11), em inglês.

### Validar a busca
Com `DATABASE_URL` definida e os embeddings gerados, dentro de `src/rag`:
```bash
pip install -r requirements-notebook.txt -r requirements-embeddings.txt
PYTHONPATH="$PWD" jupyter lab notebooks/validacao_busca.ipynb
```
