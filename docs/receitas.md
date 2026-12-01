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
É uma busca por trecho de texto, só para mostrar que os dados são consultáveis por SQL. A busca híbrida é a próxima etapa (S1-08).

## Riscos e limitações
- Os filtros são heurísticas calibradas nesta base. A conferência não foi exaustiva: podem restar textos em outros idiomas ou preparos incompletos, e pode haver receita descartada indevidamente.
- A receita `beef and mushroom ragu with spaghetti squash` foi mantida, mas parte do preparo remete a outro lugar.
- A carga não apaga do banco uma receita que uma regra nova passe a descartar; é preciso removê-la à parte.
- Os ingredientes continuam como texto. A separação em quantidade, unidade e nome é a S2-09.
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
