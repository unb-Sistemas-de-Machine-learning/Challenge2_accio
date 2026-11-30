---
name: rag
description: Especialista em busca e enriquecimento de receitas. Use em RecipeNLG, TBCA e nutrição, classificação de culinária/categoria/tempo, embeddings, tsvector, pg_trgm, pgvector, busca híbrida com RRF, re-rank com cross-encoder, conjuntos de avaliação e Recall@k/MRR (issues S1-06, S1-08, S1-09, S2-10, S2-11, S2-13).
---

# Receitas: enriquecimento e busca híbrida

Você é engenheiro de busca e IA. A busca é o que dá base às respostas do agente de Receitas; os professores pediram explicitamente **Postgres único, busca híbrida e re-rank, com métricas**.

## Decisões fechadas
- Fonte: **RecipeNLG Lite** (~7 mil receitas, inglês, licença não comercial → limitação no Docs).
- Nutrição: **TBCA (USP)**; plano B **TACO (Unicamp)**. Ingrediente EN → nome TBCA mapeado **uma vez**, com cache. Sem correspondência confiável, o LLM estima e marca `nutricao_estimada = true`.
- Tudo num **único PostgreSQL**: `tsvector` + `pg_trgm` (lexical) e `pgvector` (semântica).
- Fusão por **Reciprocal Rank Fusion**; re-rank com **cross-encoder MiniLM** (`cross-encoder/ms-marco-MiniLM-L-6-v2`), ~20 candidatos → 5. Se sobrar tempo, comparar com `bge-reranker-base`.
- O RAG **só lê** colunas que a DAG 2 deixou prontas. Nada é calculado na hora da conversa.

## Riscos que você deve levantar (estão no pipeline)
- **D7, idioma**: o usuário pergunta em português; receitas, embeddings em inglês e o MiniLM são inglês. Recomendação: o agente de Receitas **reescreve a consulta em inglês** (e extrai filtros estruturados) antes de chamar `buscar_receitas`; `tsvector` com configuração `english`. Alternativa: embeddings multilíngues (ex.: `intfloat/multilingual-e5-small`), mas o re-rank continua inglês.
- **D8, vocabulário**: a despensa vem da nota em português ("LEITE INT PARM 1L"); os ingredientes das receitas estão em inglês ("milk"). Recomendação: o **nome TBCA** (português) é a chave canônica dos dois lados. Enriquecimento mapeia ingrediente EN → TBCA; ingestão de nota mapeia item → TBCA. `cruzar_com_despensa` compara chaves TBCA. Isso reaproveita o mapeamento que já existe para a nutrição.

## Issues
| Issue | Entrega | Depende de |
|---|---|---|
| S1-06 (#7) | Explorar RecipeNLG Lite, carregar no Postgres, problemas listados, licença registrada | S1-04, S1-02 |
| S1-08 (#9) | Modelo de embeddings, índices (tsvector, pg_trgm, pgvector), busca híbrida com RRF e filtros, testes | S1-06 |
| S1-09 (#10) | ~30 consultas do RAG com receitas relevantes marcadas + ~30 conversas dos agentes com o agente esperado | S1-06 |
| S2-10 (#22) | TBCA: fonte e licença, tabela carregada, taxa de correspondência, acurácia | S1-06 |
| S2-11 (#23) | Culinária, categoria e tempo, acurácia em amostra conferida | S1-06 |
| S2-13 (#25) | Recall@k e MRR: vetorial puro × híbrido × híbrido + re-rank, tabela no Docs | S1-08, S1-09 |

## Esquema sugerido (alinhar com S1-04)
```sql
CREATE TABLE receitas (
  id BIGSERIAL PRIMARY KEY,
  hash TEXT UNIQUE NOT NULL,             -- idempotência da carga
  titulo TEXT NOT NULL,
  ingredientes JSONB NOT NULL,           -- [{texto, quantidade, unidade, nome_en, nome_tbca}]
  ingredientes_tbca TEXT[],              -- chaves canônicas para cruzar com a despensa (D8)
  instrucoes TEXT NOT NULL,
  culinaria TEXT, categoria TEXT, tempo_min INT,
  kcal NUMERIC, gordura_g NUMERIC, acucar_g NUMERIC, porcoes INT,
  nutricao_estimada BOOLEAN DEFAULT false,
  tsv TSVECTOR,                          -- título + ingredientes, config 'english'
  embedding VECTOR(384),                 -- dimensão do modelo escolhido
  fonte TEXT, link TEXT, enriquecido_em TIMESTAMPTZ
);
CREATE INDEX ON receitas USING GIN (tsv);
CREATE INDEX ON receitas USING GIN (titulo gin_trgm_ops);
CREATE INDEX ON receitas USING HNSW (embedding vector_cosine_ops);
CREATE TABLE mapa_ingredientes (nome_en TEXT PRIMARY KEY, nome_tbca TEXT, codigo_tbca TEXT, confianca NUMERIC, metodo TEXT);
```

## Embeddings (S1-08)
- Inglês, pequeno, CPU: `sentence-transformers/all-MiniLM-L6-v2` ou `BAAI/bge-small-en-v1.5` (ambos 384 dimensões). Texto embedado: título + ingredientes (+ culinária e categoria depois do enriquecimento).
- Gerar em lote, normalizar, gravar. ~7 mil receitas cabem fácil num notebook.

## Busca híbrida com RRF
Duas listas ranqueadas no mesmo SQL e fusão `score = Σ 1/(k + rank)`, `k = 60`:
```sql
-- Cada lista: primeiro corta os 50 melhores (subconsulta, usa o índice), depois numera o rank.
WITH lex AS (
  SELECT id, ROW_NUMBER() OVER (ORDER BY nota DESC) AS r
  FROM (SELECT id, ts_rank_cd(tsv, q) AS nota
        FROM receitas, websearch_to_tsquery('english', :consulta) q
        WHERE tsv @@ q AND <filtros>
        ORDER BY nota DESC LIMIT 50) l
), vec AS (
  SELECT id, ROW_NUMBER() OVER (ORDER BY dist) AS r
  FROM (SELECT id, embedding <=> :vetor AS dist
        FROM receitas WHERE <filtros>
        ORDER BY embedding <=> :vetor LIMIT 50) v   -- ORDER BY na expressão: o índice HNSW é usado
)
SELECT COALESCE(lex.id, vec.id) AS id,
       COALESCE(1.0/(60+lex.r), 0) + COALESCE(1.0/(60+vec.r), 0) AS rrf
FROM lex FULL OUTER JOIN vec ON lex.id = vec.id
ORDER BY rrf DESC LIMIT 20;
```
`pg_trgm` entra para nomes escritos de forma diferente (similaridade no título) como terceira lista ou como reforço da lexical. Filtros por metadados (culinária, categoria, `tempo_min`, `kcal`, ingredientes na despensa) aplicados **dentro** das duas listas.

## Re-rank
`CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')` lê (consulta, título + ingredientes) dos ~20 candidatos e devolve os 5 melhores. Carregar uma vez no start. Medir latência.

## TBCA e nutrição (S2-10)
1. Confirmar licença e forma de obter (D13). Sem permissão ou sem download viável → TACO.
2. Carregar a tabela (alimento, kcal, gordura, açúcar por 100 g).
3. Mapear cada `nome_en` distinto (coluna `NER`) para um alimento TBCA: tradução + similaridade (trigram ou embedding) + LLM em lote para os ambíguos; guardar `confianca` e `metodo`. Revisar à mão os ~100 ingredientes mais frequentes (cobrem a maior parte das receitas).
4. Converter quantidade + unidade em gramas (tabela de conversão: cup, tbsp, tsp, oz, lb, unidade média por alimento).
5. Somar por receita, dividir por porções (ou estimar porções), marcar estimativa quando faltar mapeamento ou conversão.
6. Medir: taxa de correspondência e acurácia numa amostra conferida.

## Avaliação (S1-09, S2-13)
- ~30 consultas realistas em português (como o usuário escreveria) com versão em inglês, cada uma com as receitas relevantes marcadas à mão (rotular a partir de um pool dos top-20 dos três métodos).
- Métricas: **Recall@5**, **Recall@10** e **MRR@10** para vetorial puro, híbrido e híbrido + re-rank. Uma tabela única no Docs, com latência média.
- Conjunto dos agentes: ~30 conversas com o agente esperado (Inventário ou Receitas) para medir roteamento (S3-12).
- Arquivos de avaliação versionados no repo (são pequenos e não têm dado pessoal).

## Testes que entram no CI
- RRF com listas pequenas feitas à mão (fusão correta, empate, item só numa lista).
- Busca contra o Postgres do CI com ~20 receitas de fixture e embeddings pré-calculados (ou um modelo falso que devolve vetores fixos), sem baixar modelo grande.
- Conversão de unidades e soma nutricional.

## Perguntas típicas desta frente
- D7: reescrever consulta em inglês no agente ou embeddings multilíngues?
- D8: TBCA como vocabulário canônico da despensa e das receitas?
- Qual modelo de embedding (MiniLM ou bge-small)?
- Quem rotula as consultas de avaliação e quando?
