# rag

Camada de **dados de receitas e busca**: onde as receitas são carregadas, enriquecidas e buscadas.

## O que vai ficar aqui
- **Carga do RecipeNLG Lite** no PostgreSQL (issue S1-06).
- **Padronização de ingredientes.**
- **Enriquecimento nutricional** com a **TBCA (USP)**; plano B: TACO (Unicamp). Ingredientes em inglês são mapeados uma vez para o nome da TBCA, com cache. Sem correspondência confiável, o LLM estima e o valor fica marcado como **estimativa**.
- **Classificação** de culinária, categoria da refeição e tempo de preparo.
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
**Recall@k** e **MRR**, comparando vetorial puro, híbrido e híbrido com re-rank.

## Licença e limitação
O RecipeNLG Lite é em inglês e tem licença **só não comercial**. Isso é registrado como limitação no Docs.

## Frente
Engenharia de Dados (Yan). As funções daqui são chamadas pelas DAGs de `src/airflow`.

## Como rodar (baixar e explorar os dados)
```bash
cd src/rag
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements-notebook.txt
python -m receitas.baixar
PYTHONPATH="$PWD" jupyter lab notebooks/exploracao_recipenlg.ipynb
```
Os dados são gravados em `data/raw/`, fora do Git. A lista de problemas dos dados está no fim do notebook.

### Criar a tabela
Com o banco do Compose no ar, na raiz do repositório:
```bash
docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < src/rag/sql/001_receitas.sql
```
O SQL pode ser reaplicado sem apagar dados. Ele **não altera** uma tabela `receitas` que já exista com outro formato: mudanças entram em novos arquivos numerados em `sql/`. Esta tabela foi criada antes das migrações da S1-04 e precisa ser alinhada com elas.

### Testes
`pytest` roda os testes sem banco e pula os de integração. Para rodá-los, defina `TEST_DATABASE_URL` apontando para um PostgreSQL de teste. Eles criam e apagam o esquema `teste_rag`.
