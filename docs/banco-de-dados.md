# Banco de dados: PostgreSQL e a busca híbrida

O projeto usa **um único PostgreSQL 16** (imagem `pgvector/pgvector:pg16`) para dados relacionais (despensa, notas, receitas) e para os três tipos de busca de receitas. Manter tudo em um só banco evita sincronizar dois sistemas e permite cruzar despensa e receitas na mesma consulta.

As extensões são criadas na primeira subida do banco por [`src/infra/db/init/01-extensoes.sql`](../src/infra/db/init/01-extensoes.sql). As tabelas virão por migrações (issue S1-04). Como a carga das receitas veio antes, a tabela `receitas` já existe em SQL próprio (ver [receitas.md](receitas.md)) e precisa ser alinhada com essas migrações.

## As três formas de busca

| Técnica | Extensão | Pergunta que responde | Ponto forte | Limitação |
|---|---|---|---|---|
| Lexical | `tsvector` (nativo, sem instalação) | "Quais receitas contêm esta palavra?" | Preciso, rápido, entende variações (`eggs` casa com `egg`) | Não entende sinônimos nem contexto |
| Texto aproximado | `pg_trgm` | "Quais textos se parecem com este, mesmo com erro?" | Tolera erro de digitação e de OCR | Compara letras, não significado |
| Vetorial | `pgvector` (`vector`) | "Quais receitas têm significado parecido?" | Acha o que as palavras exatas não acham | Depende do modelo de embeddings; pode errar o que é literal |

Na busca da aplicação, as listas de resultados são fundidas com **Reciprocal Rank Fusion (RRF)** e reordenadas por um **cross-encoder** (cerca de 20 candidatos para 5). Cada técnica cobre a falha da outra. A fusão já está implementada ([receitas.md](receitas.md)); o re-rank ainda não (S2-13).

## Como cada uma funciona

### `tsvector`: busca por palavra
O texto é reduzido a *lexemas* (raízes das palavras, sem as palavras vazias) e guardado num índice. A consulta passa pelo mesmo processo, então `eggs` vira `egg` e casa.

```sql
SELECT titulo FROM receita
WHERE to_tsvector('english', ingredientes) @@ plainto_tsquery('english', 'eggs');
```
Resultado no exemplo: "Chicken fried rice" e "Egg omelette", as duas que contêm ovo.

Em produção: coluna `tsvector` gerada e índice **GIN**.

### `pg_trgm`: texto aproximado
O texto é dividido em *trigramas* (grupos de 3 letras). Dois textos parecidos compartilham muitos trigramas, e `similarity()` devolve um valor de 0 a 1.

```sql
SELECT titulo, similarity(titulo, 'chiken fried ryce') AS parecido
FROM receita ORDER BY parecido DESC;
```
Resultado no exemplo: "Chicken fried rice" com 0,54; as outras com 0,00. Por isso ele serve para casar o item lido pelo OCR ("LEITE INT PARM") com o catálogo, mesmo com ruído.

Em produção: índice **GIN** com `gin_trgm_ops`.

### `pgvector`: busca por significado
Um modelo de embeddings transforma o texto de cada receita em um vetor de números. Textos de significado parecido ficam com vetores próximos. O operador `<=>` mede a distância de cosseno (0 = idêntico).

```sql
SELECT titulo, emb <=> '[0.85,0.05,0.1]' AS distancia
FROM receita ORDER BY emb <=> '[0.85,0.05,0.1]' LIMIT 3;
```
Resultado no exemplo (vetores de 3 dimensões, só para ilustrar): "Chicken fried rice" 0,008; "Egg omelette" 0,031; "Tomato pasta" 0,821. Em produção os vetores têm centenas de dimensões e usam índice **HNSW**.

## Riscos e limitações
- **Idioma:** as receitas (RecipeNLG Lite) estão em inglês e o usuário fala português. A consulta precisa ser reescrita em inglês antes da busca; isso caberá aos agentes e ainda não está implementado.
- **Escolha do modelo de embeddings** afeta diretamente a qualidade da busca vetorial; será medida com Recall@k e MRR (S2-13).
- **Índices vetoriais** trocam um pouco de precisão por velocidade (busca aproximada).
- Os exemplos acima usam dados fictícios mínimos, apenas para demonstrar o funcionamento.
