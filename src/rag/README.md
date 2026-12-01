# rag

Camada de **dados de receitas e busca**: onde as receitas são carregadas, enriquecidas e buscadas.

**Já existe:** carga, embeddings, índices e busca híbrida com RRF. **Ainda não:** padronização de ingredientes, enriquecimento, re-rank e conjunto de avaliação.

## O que esta camada cobre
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

### Criar a tabela e os índices
Com o banco do Compose no ar, na raiz do repositório:
```bash
cat src/rag/sql/*.sql | docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```
O SQL pode ser reaplicado sem apagar dados. Ele **não altera** uma tabela `receitas` que já exista com outro formato: mudanças entram em novos arquivos numerados em `sql/`. Esta tabela foi criada antes das migrações da S1-04 e precisa ser alinhada com elas.

### Testes
`pytest` roda os testes sem banco e pula os de integração. Para rodá-los, defina `TEST_DATABASE_URL` apontando para um PostgreSQL de teste. Eles criam e apagam o esquema `teste_rag`.

### Carregar as receitas
Depois de baixar os dados, com o banco no ar, dentro de `src/rag`:
```bash
export DATABASE_URL=postgresql://USUARIO:SENHA@127.0.0.1:5432/BANCO   # valores do seu .env
python -m receitas.carga
```
A carga aplica o esquema, pode ser repetida sem duplicar e imprime um relatório. Uma receita é identificada pelo hash do título com o texto original dos ingredientes.

| Descarte | Regra | Receitas |
|---|---|---|
| `na_lista_de_exclusao` | `uid` listado em `receitas/exclusoes.csv`, com o motivo: outro idioma, spam ou preparo ausente, achados em conferência | 12 |
| `sem_ingredientes` | não sobra ingrediente depois de remover itens vazios e `none none` | 179 |
| `sem_preparo` | há link ou aviso e menos de 150 caracteres de texto antes dele | 92 |
| `em_holandes` | heurística por palavras comuns do holandês | 510 |

Cada receita conta em um só motivo, o primeiro nesta ordem. De 7.198 lidas, 6.405 são carregadas. Nas receitas mantidas, itens vazios e `none none` são removidos de `ingredientes_texto` e `ner_texto`.

Limitações: as regras são heurísticas; a conferência não foi exaustiva e ainda pode haver textos em outros idiomas ou preparos incompletos. A carga não apaga do banco uma receita que uma regra nova passe a descartar.

### Gerar os embeddings
Com as receitas carregadas e `DATABASE_URL` definida, dentro de `src/rag`:
```bash
pip install -r requirements-embeddings.txt   # PyTorch só para CPU
python -m receitas.embeddings
```
Só gera o que falta: receitas sem vetor ou cujo título, nomes de ingredientes ou modelo mudaram. Na primeira execução, o modelo é baixado do Hugging Face. Depois de uma carga que insira ou altere receitas, rode o comando de novo.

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

Filtros diferentes se acumulam. Receita sem o dado não passa no filtro. **Culinária, categoria, tempo e nutrição ainda estão vazios**, então esses filtros não devolvem nada até o enriquecimento (S2-10 e S2-11).

### Validar a busca
Com `DATABASE_URL` definida e os embeddings gerados, dentro de `src/rag`:
```bash
pip install -r requirements-notebook.txt -r requirements-embeddings.txt
PYTHONPATH="$PWD" jupyter lab notebooks/validacao_busca.ipynb
```
