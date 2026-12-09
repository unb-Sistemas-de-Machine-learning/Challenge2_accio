# Conjuntos de avaliação do RAG e dos agentes (S1-09)

Dois arquivos pequenos, versionados, sem dado pessoal. Servem para medir a busca de receitas (S2-13) e o roteamento do supervisor (S3-12) com os mesmos casos em toda rodada.

| Arquivo | O que tem | Quem usa |
|---|---|---|
| [`src/rag/avaliacao/consultas.json`](../src/rag/avaliacao/consultas.json) | 30 consultas de receitas, com as receitas relevantes marcadas | S2-13: Recall e MRR de vetorial, híbrido e híbrido com re-rank |
| [`src/agents/avaliacao/conversas.json`](../src/agents/avaliacao/conversas.json) | 31 mensagens ao supervisor, com as rotas e as tools esperadas | S3-12: acerto de roteamento, tools, custo e latência |

## Consultas da busca

- **Temas (30):** ingrediente principal (8), culinária (5), tipo de prato (5), restrição alimentar (4), intenção ou humor (3), erro de digitação (2) e "o que tenho em casa" (3).
- **Cada consulta** traz o pedido em português como o usuário escreveria (`pt`), a versão em inglês que o agente de Receitas deve gerar (`en`, decisão D7), o **critério de relevância** escrito e as receitas relevantes. As consultas de erro de digitação só têm a versão em inglês, porque o erro é do texto em inglês.
- **A busca roda sobre `en`.** O `pt` fica para medir, se quisermos, quanto se perde sem reescrever o pedido.
- **Receita é identificada pelo `hash`** da base (título e ingredientes), que não muda entre cargas, ao contrário do `id`.

### Como foi montado
1. As 6.405 receitas carregadas e os vetores foram gerados do zero (um banco novo, só para isto).
2. Para cada consulta em inglês, juntei os **15 primeiros** de três métodos: busca vetorial, busca por palavra e busca híbrida (RRF com título parecido). Deu 891 candidatos, de 17 a 36 por consulta.
3. Uma IA (Claude) leu título e ingredientes de cada candidato e julgou contra o critério da consulta, em 02/12/2026. Quando a lista de ingredientes estava cortada e a decisão dependia dela, leu a lista inteira. O resultado: **458 relevantes** e 433 não relevantes (mediana de 14 relevantes por consulta, de 2 a 36).
4. O arquivo guarda também os candidatos julgados **não relevantes**, para qualquer pessoa poder auditar.
5. Em 07/12, ao medir a busca (S2-13), mais 15 receitas sem julgamento foram avaliadas com os mesmos critérios (5 relevantes); ver [`avaliacao-busca.md`](avaliacao-busca.md).

### Como usar nas métricas
- **Recall@k** passa a ser `acertos no top k / min(k, número de relevantes)`. Com 14 relevantes em média, o Recall clássico (acertos sobre todos os relevantes) nunca passaria de 0,36 no top 5, e não diferenciaria os métodos. O limite `min(k, relevantes)` pergunta "o top k está cheio de relevantes?".
- **Precision@5** e **MRR@10** entram junto, pelo mesmo motivo.
- As consultas com poucos relevantes (r11 grão de bico, r27 carbonara) mostram o contrário: base pequena para o assunto.

### Limitações
- **Julgador único e é uma IA.** Pode errar nos casos de fronteira (por exemplo, "pasta fagioli" sem carne, ou um chili como prato mexicano). A revisão por uma pessoa de uma amostra de 10 consultas está pendente; a taxa de discordância entra aqui quando vier.
- **Viés de agrupamento (*pooling*).** Só foram julgados candidatos que os três métodos trouxeram. Uma receita relevante que nenhum trouxe não está no conjunto, e isso favorece um pouco esses métodos. O re-rank, que reordena os mesmos candidatos, é pouco afetado; um método novo que traga receitas diferentes seria subestimado.
- **Não mede filtros** (tempo, calorias, culinária): a base ainda não tem essas colunas (S2-10 e S2-11). Medimos só o texto do pedido.
- **Receitas em inglês**, de uma única base, e critérios de restrição (vegano, sem glúten, sem leite) julgados pelos ingredientes listados, sem garantia de segurança alimentar.
- Os números iniciais dos três métodos, quando lidos de forma informal neste conjunto, saíram na ordem esperada (híbrido acima do vetorial e do lexical), mas, pelo viés acima, não substituem a medição da S2-13.

## Conversas dos agentes

- **Rotas** (as do supervisor): `inventario`, `receitas` e `responder` (o supervisor responde sozinho). Cada conversa lista as **rotas esperadas em ordem**: um pedido como "comprei ovos e leite, o que posso fazer?" passa por `inventario` e depois `receitas`.
- **Categorias:** despensa (8), receita (8), nota (5, com imagem), mista (5), fora do escopo (4) e preferência de perfil (1).
- **Tools esperadas** por conversa (`consultar_despensa`, `ler_nota`, `buscar_receitas`, `cruzar_com_despensa` e as demais do skill de agentes), para medir se o agente usou a ferramenta certa. Pedidos de preferência e fora do escopo não chamam nenhuma.
- **`despensa_base`:** a despensa de partida (12 itens, com validades relativas a 02/12/2026) para as conversas que dependem do que há em casa, de modo que o S3-12 possa conferir a resposta contra o estado real.
- **Casos de risco incluídos de propósito:** nota de farmácia (o porteiro deve recusar ou pedir confirmação), nota repetida (deve avisar sem criar rascunho), pedido vegano (a busca não garante a restrição; a resposta deve avisar), aconselhamento de saúde e preço (fora do escopo).
- **Limitações:** as mensagens foram escritas por quem montou o conjunto, não por usuários; a definição de "esperado" para pedidos mistos é uma decisão de projeto (um pedido de receita com despensa vai direto para `receitas`, que usa `cruzar_com_despensa`). A revisão por outra pessoa está pendente.

## Revisão por outra pessoa (critério de aceite da issue)

Para a revisão das consultas há uma folha com 10 consultas (`folha_de_revisao.md`): cada candidato com o julgamento da IA e a lista de ingredientes. Quem revisa marca com `?` os julgamentos de que discorda, e a taxa de discordância é registrada neste documento. As conversas dos agentes são curtas e podem ser lidas direto no arquivo.
