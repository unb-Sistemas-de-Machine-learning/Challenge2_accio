# Agentes: supervisor e especialistas

O chat do app é atendido por três agentes feitos em LangGraph: um **supervisor** e dois **especialistas independentes**, Inventário e Receitas. O usuário fala só com o supervisor. Esta página descreve o desenho, as decisões, o que foi medido e o que ainda não funciona. A conexão com o LLM e com o LangFuse está em [`agentes-llm.md`](agentes-llm.md).

## Desenho

```mermaid
flowchart TD
    U([mensagem do usuário]) --> S[supervisor<br/>decide o plano]
    S -->|etapas vazias| F([resposta do supervisor])
    S -->|inventario| I[Inventário<br/>despensa e leitura de nota]
    S -->|receitas| R[Receitas<br/>busca, cruzamento, modo de preparo]
    I -->|próxima etapa do plano| R
    I -->|plano acabou| F2([fim])
    R -->|plano acabou| F2
```

- **Supervisor.** Lê a conversa e devolve um plano com saída estruturada (`Decisao`): a lista ordenada de especialistas que devem atuar (`etapas`) ou, se nenhum se aplica, a própria resposta. Exemplos: "o que tenho?" vira `["inventario"]`; "comprei ovos, o que faço pro jantar?" vira `["inventario", "receitas"]`; "oi" vira `[]` com uma resposta curta.
- **Especialistas.** Cada um é um agente ReAct (`create_agent`): o modelo decide qual tool chamar, lê o resultado e repete até responder sem chamar nada. Eles não conversam entre si. Para o estado da conversa, cada um devolve **só a resposta final**, sem as chamadas de tool.
- **Memória do agente.** `MemorySaver` do LangGraph, uma conversa por `thread_id`, permanece só enquanto a API está em execução. O transcript visível do Chat é persistido no PostgreSQL por usuário, mas não é reenviado ao modelo para reconstruir o contexto; após reiniciar a API, mensagens continuam na tela e o agente começa sem o contexto antigo.
- **Limites contra laço.** O `recursion_limit` (30 passos) vale só para o grafo do supervisor: cada especialista é um grafo próprio e não herda esse limite. Num teste real (06/12), um filtro de categoria vazio fez o agente de Receitas repetir a busca sem parar. Por isso cada especialista tem um teto de chamadas ao modelo por turno (8 no Inventário, 10 no Receitas) e um teto por tool (`buscar_receitas` 3, `cruzar_com_despensa` 4). Ao estourar o teto, o usuário recebe "Não consegui concluir o pedido desta vez. Pode reformular, com menos restrições?". Busca vazia por causa de filtro devolve um aviso que manda repetir uma única vez sem o filtro.
- **Dono da despensa.** Desde 06/12 a API tem contas (D14 revertida na `feat/app`) e cada serviço de despensa recebe o `usuario_id`. O `conversar` coloca o usuário em `config["configurable"]["usuario_id"]`, e as tools o leem do parâmetro `config: RunnableConfig`, que o LangChain injeta e **não mostra ao modelo**. Assim o LLM não consegue consultar nem alterar a despensa de outra pessoa, mesmo que o texto do usuário peça. Sem usuário na execução, a tool falha (`UsuarioAusente`) em vez de usar um padrão silencioso. O chat de terminal usa a conta inicial criada pela migração 003 (`--usuario-id` troca).

### Por que um plano e não um laço

O supervisor decide **uma vez por turno**, e as arestas executam o plano. A alternativa (voltar ao supervisor depois de cada especialista) custa uma chamada de LLM a mais por turno e deixa o roteamento mais difícil de testar. O conjunto de avaliação tem conversas mistas que exigem dois especialistas em ordem, e o plano ordenado cobre esse caso.

## Tools

Todas importam os **mesmos serviços** que a API usa (decisão D9), em processo, sem HTTP. O nome, os tipos e a docstring de cada tool são o que o modelo lê para decidir quando e como usá-la.

| Agente | Tool | O que faz |
|---|---|---|
| Inventário | `consultar_despensa` | Lista os itens do usuário com id, quantidade e unidade |
| Inventário | `adicionar_item` | Cria um item (origem `chat`) |
| Inventário | `atualizar_item` | Muda a quantidade total |
| Inventário | `remover_item` | Remove um item |
| Inventário | `ler_nota` | Lê a foto com o OCR, checa repetição e cria o rascunho para revisão |
| Receitas | `consultar_despensa` | A mesma tool de leitura do Inventário |
| Receitas | `buscar_receitas` | Busca híbrida (RRF) com re-rank, 5 melhores, com filtros |
| Receitas | `cruzar_com_despensa` | Diz o que a receita tem, o que falta e a cobertura |
| Receitas | `ver_receita` | Ingredientes com quantidade e modo de preparo |

Um dado inválido (unidade fora das sete aceitas, quantidade negativa, item inexistente) volta ao modelo como `{"erro": ...}`, para ele se corrigir ou perguntar ao usuário, e não como exceção.

## Decisões

- **D7, idioma.** O acervo de receitas está em inglês e o usuário fala português. O agente de Receitas reescreve o pedido em inglês, extrai os filtros pedidos e responde em português, traduzindo título e ingredientes e mantendo o título original entre parênteses.
- **D8, vocabulário (provisória).** A despensa tem nomes em português ("arroz") e as receitas, em inglês ("rice"). O **modelo traduz** os nomes da despensa ao chamar `cruzar_com_despensa`; a comparação e a lista do que falta são determinísticas, com busca de texto em inglês do Postgres (ignora plural e caixa). Água e sal são presumidos e não entram em "falta". A solução definitiva, com o nome da TBCA como chave dos dois lados, depende da S2-10.
- **D9, tools em processo.** Importar os serviços evita rede interna e duplicação de regra. A API e os agentes compartilham o código e os testes dele.
- **Prompts versionados.** Ficam em `agentes/prompts/*.md`, com a versão na primeira linha (`supervisor-v3`, `inventario-v6`, `receitas-v4`; a última troca, em 07/12, acrescentou a leitura de nota). A versão fica disponível em `agente.versao_do_prompt`, para ir ao metadado do trace (S2-15).
- **Anti-alucinação.** O agente de Receitas só sugere receitas que a busca devolveu, cita título e id, e só afirma o que a pessoa consegue fazer depois de `cruzar_com_despensa`. O modo de preparo é a tradução do texto de `ver_receita`, sem passos acrescentados.

## Rastreio no LangFuse (S2-15)

`conversar(grafo, texto, conversa_id, rastreador=..., ambiente="teste" | "demo", tags=(...))` liga o turno ao LangFuse pelo `CallbackHandler` do LangChain. Sem instrumentar nada à mão, cada turno vira um traço chamado `turno`, com os nós `supervisor`, `inventario` e `receitas`, e dentro deles as chamadas ao modelo e cada tool com entrada e saída.

- **Sessão = conversa.** O `conversa_id` vira `langfuse_session_id`: os turnos de uma conversa aparecem juntos, e o painel soma custo e tempo por sessão.
- **Tags.** Todo turno leva `teste` ou `demo` (padrão `teste`, para uma conversa de demonstração nunca ser marcada por engano) mais tags livres, como `s3-12`.
- **Versão dos prompts.** Vai no metadado do turno (`versoes_dos_prompts`: supervisor, inventario, receitas), para comparar resultados entre versões do prompt.
- **Um rastreador por turno.** Crie com `criar_rastreador(config)`; em scripts curtos, chame `langfuse.flush()` antes de sair.

**Verificado em 02/12/2026** com o DeepSeek real, em dois turnos de uma conversa (sessão `s2-15-4ca477`): o painel mostra o turno com 20 e 26 observações, as tools chamadas (`consultar_despensa`, `remover_item`; `buscar_receitas`, `cruzar_com_despensa`), o tempo de cada turno (4,3 s e 11,6 s) e as tags `teste` e `s2-15` ligadas à sessão. Tokens de entrada, saída e cache aparecem por chamada.

**Custo em dólar.** O modelo se chama `deepseek-flash` e o LangFuse não traz preço para ele, então o custo aparece zero até o modelo ser cadastrado em *Settings > Models* do projeto. Preços por milhão de tokens, da [página da DeepSeek](https://api-docs.deepseek.com/quick_start/pricing/), em tarifa de **fora do pico**: entrada com cache miss US$ 0,15, entrada com cache hit US$ 0,003 (tipo de uso `input_cache_read`) e saída US$ 0,60.

A DeepSeek cobra o **dobro no pico**: 01h–04h e 06h–10h UTC, de segunda a sexta, exceto feriados chineses (22h–01h e 03h–07h em Brasília). O LangFuse aceita um preço só por modelo, então o custo registrado usa a tarifa de fora do pico e é, em conversas feitas no pico, **até 2× menor que o real**. A estimativa da S3-12 deve citar os dois valores. Os tokens (entrada, saída e cache) são gravados por chamada e permitem recalcular o custo.

## Conversar com o agente no terminal

O comando abre um chat com o grafo real (supervisor, especialistas, DeepSeek, LangFuse). Ele mostra, a cada mensagem, as tools que o agente chamou (`·`), o que elas devolveram (`→`), a rota do supervisor e o link do traço no LangFuse.

```bash
cd src/agents
# banco com a despensa e as receitas carregadas (src/rag); o .env precisa de LLM_* e LANGFUSE_*
export DATABASE_URL=postgresql://USUARIO:SENHA@127.0.0.1:PORTA/receitas
PYTHONPATH=.:../api:../rag python -m agentes.conversa --esquema meu_teste --despensa-de-exemplo
```

- `--esquema NOME` cria um esquema isolado no banco (apagando o anterior), para não mexer na despensa real; `--despensa-de-exemplo` o enche com os 12 itens das conversas de teste. Sem `--esquema`, o chat usa a despensa que está no banco.
- `--ambiente demo` marca a conversa como demonstração no LangFuse (o padrão é `teste`). `--sem-rastreio` desliga o LangFuse e `--silencioso` esconde as tools. `/sair` encerra.
- `PYTHONPATH` é necessário porque os agentes importam a API (`app`) e o RAG (`receitas`) como bibliotecas; no pytest isso vem do `pytest.ini`.
- Precisa de um ambiente com `src/agents/requirements.txt` e `src/rag/requirements-embeddings.txt` (o MiniLM carrega na primeira busca de receita).

Experimentos para entender o desenho:

1. **Roteamento.** Mande "o que tenho em casa?", "me sugere um jantar" e "oi". Veja a `rota` mudar: `inventario`, `receitas` e resposta direta.
2. **Plano misto.** "comprei 6 ovos, o que faço pro jantar?" roda `['inventario', 'receitas']`, nessa ordem. Compare com `acabou o feijão`.
3. **Memória.** Peça receitas e depois "como faço a segunda?". Reinicie o comando e repita: sem a memória, ele não sabe de qual receita você fala.
4. **D7 e D8.** Observe nas tools `buscar_receitas` e `cruzar_com_despensa` que o modelo reescreve o pedido e traduz a despensa para o inglês.
5. **Fora do escopo e erro.** Pergunte "qual a capital da França?" (o supervisor responde sozinho, sem tools). Tente "adiciona 0 kg de arroz" e veja o `{"erro": ...}` voltar ao modelo.
6. **Traço.** Abra o link do traço e compare com o que o terminal mostrou: o LangFuse tem as mesmas tools e também os prompts completos, os tokens e o tempo.

## Como testamos

Há dois níveis, e os dois são necessários.

1. **No CI, sem LLM** (65 testes). O modelo é um `ModeloFalso` que devolve uma sequência combinada de respostas e chamadas de tool. As tools rodam contra o Postgres do CI. Testa-se o laço de cada agente, o caminho completo de "o que posso cozinhar hoje?" (despensa semeada, busca e cruzamento), as arestas do supervisor, a memória por conversa, o isolamento entre conversas, a falha de infraestrutura e que só a resposta final entra no histórico. Um grupo de testes usa a **conexão de produção** (`psycopg.connect`, sem autocommit), para provar que a alteração é confirmada. Na CI (`CI=true`) a falta de `TEST_DATABASE_URL` **falha** o teste em vez de pulá-lo.
2. **Manual, com o LLM real.** O modelo falso não revela falhas de prompt. Rodar o DeepSeek de verdade achou, entre outros: o agente anexando avisos de validade que ninguém pediu, o Inventário comentando a parte de receita de um pedido misto, e o Receitas acrescentando um passo que a receita não tinha. Cada um virou uma regra no prompt e, quando possível, um teste.

### Acerto do roteamento (31 conversas do S1-09)

| Versão do prompt | Acertos | Observação |
|---|---|---|
| `supervisor-v1` | 28 de 31 (90%) | Chamava o Inventário antes do Receitas sem necessidade (2 casos) e não sabia que havia uma foto (1 caso) |
| `supervisor-v2` | 31 de 31 | **Ajustada olhando os erros do próprio conjunto**: não mede generalização |

O número que vale como estimativa é o **90% da primeira versão**. A avaliação final (S3-12), com 15 conversas novas, está em [`avaliacao-agentes.md`](avaliacao-agentes.md). A foto é sinalizada ao supervisor pela marca `[imagem anexada]` no texto; o endpoint de chat (S3-02) precisa incluí-la e **remover essa marca do texto digitado pelo usuário**, para ela não ser forjada.

**O gabarito também foi mexido.** Ao rodar o agente real, o comportamento correto diferiu do que eu tinha escrito em `tools_esperadas` em quatro conversas: `a04` e `d05` (alterar quantidade exige consultar antes), `a05` (remover exige consultar antes) e `a07` (a mensagem trocou "tomate" por "queijo minas", porque o tomate já está na despensa-base e o caso deixava de testar "adicionar item novo"). As rotas esperadas não mudaram, só as tools. Na versão 2 do conjunto (06/12), com o vencimento fora do produto, `a03` e `a08` continuam no Inventário sem tool (a resposta deve dizer que o app não acompanha validade) e `d03` virou outro pedido misto ("usei os 4 tomates..."); a medição de 31/31 é da versão 1. Mesmo assim, o resultado do roteamento é evidência manual, reproduzível apenas rodando o LLM real; o CI não o mede.

## Perfis e o endpoint de chat (S3-02)

**Perfis.** O perfil do usuário (`pratico` ou `nutricao`) chega ao agente de Receitas por `config["configurable"]["perfil"]`, como o usuário, e um middleware (`dynamic_prompt`) acrescenta ao prompt as instruções do perfil, cada uma em arquivo versionado (`perfil_pratico.md` e `perfil_nutricao.md`):
- **Prático:** prioriza tempo e o que já há na despensa e não mostra números.
- **Nutrição:** mostra calorias, gordura, carboidrato, proteína e açúcar por porção, converte pedidos como "até 500 calorias" em filtro (`kcal_max=500`), diz quando o valor é estimativa e cita a TACO.

O perfil também vira tag no LangFuse (`perfil:nutricao`). Os dois perfis usam o **mesmo agente**: o perfil é preferência, não um especialista novo.

**Receitas citadas com saída estruturada.** O agente de Receitas termina sempre com `RespostaDeReceitas`: o texto ao usuário e os ids das receitas sugeridas. O supervisor só aceita ids que a busca devolveu **no mesmo turno**, sem repetir e no máximo 3, para o modelo não inventar receita. Ele também guarda o último `cruzar_com_despensa` de cada receita citada.

**Montagem da resposta do app** ([`receitas_citadas.py`](../src/agents/agentes/receitas_citadas.py)). Cada id vira uma `ReceitaCitada` do contrato:
- **Do acervo**, sem passar pelo LLM: nutrição por porção, porções, tempo de preparo e link.
- **De uma única chamada ao LLM** por turno (prompt `receitas-citadas-v1`), que traduz título, ingredientes com quantidade e modo de preparo e marca cada ingrediente como "tenho" ou "falta". Quando há cruzamento no turno, é ele que decide; sem cruzamento, o LLM compara com a despensa.
- **Quando o acervo não tem** porções ou tempo, vale a estimativa do LLM. Sem passos, a receita aponta para o link.
- **Nutrientes fora do acervo:** gordura saturada, fibras e sódio não vêm da TACO por receita e ficam vazios. `estimada` é sempre verdadeiro, porque o valor é calculado a partir de ingredientes mapeados por LLM, não medido em laboratório.
- **Se essa chamada falhar,** a resposta em texto continua e a lista de receitas vem vazia (registrado no log).

**`POST /chat`** ([`servico_de_chat.py`](../src/agents/agentes/servico_de_chat.py) e [`src/api/app/servicos/chat.py`](../src/api/app/servicos/chat.py)):
- **Carga:** a API carrega o supervisor uma vez, na subida, quando `AGENTES_LIGADOS=1`. Com `MOCK=1`, responde o exemplo do contrato; sem nenhum dos dois, `501`.
- **Usuário:** vem do token. A conversa fica guardada como `usuario:conversa_id`, então o mesmo `conversa_id` enviado por outra conta abre uma conversa vazia, e não a de outra pessoa.
- **Conversa nova:** sem `conversa_id`, a API cria um (`c-` mais 8 caracteres) e o devolve.
- **Rastreio:** o turno e a montagem das receitas vão ao LangFuse com as tags `app`, a do perfil e a do ambiente (`AMBIENTE_DO_CHAT`, padrão `teste`; na demo, `demo`).
- **Contrato:** receita que não passa na validação do contrato fica de fora, sem derrubar a resposta.

## Leitura de nota e porteiro (S3-01)

A foto da nota vai no próprio `POST /chat` (`imagem_base64`). O caminho é:

1. O supervisor manda a mensagem com foto direto ao Inventário, sem chamar o modelo para decidir: o destino é sempre o mesmo.
2. O Inventário chama `ler_nota`, que usa os **mesmos serviços** do `POST /notas`: OCR, detecção de nota repetida e gravação do rascunho.
3. O **porteiro** marca o que não é alimento (limpeza, higiene, casa, animais, farmácia, refeição de restaurante). Se mais da metade dos itens for assim, a nota "não parece de mercado". Como o OCR erra letras, palavras com 7 letras ou mais aceitam uma de diferença: no teste no celular (07/12), "SHAMPOO" foi lido como "SHAMPO" e passou pelo porteiro antes dessa regra. Um teste confere que nenhum alimento do catálogo é recusado.
4. A resposta traz o texto do agente e o `rascunho_nota_id`; o app abre a tela de revisão. **Nada entra na despensa sem o usuário confirmar**, e no turno com foto as tools de adicionar e alterar recusam gravar.

A imagem chega à tool pela configuração da execução, como o `usuario_id`: ela não é enviada ao modelo de linguagem, não fica na memória da conversa e não vai para o LangFuse (há teste para os três). O modelo vê as descrições dos itens lidos.

**Decisões.** O porteiro é código no serviço de ingestão, e não instrução no prompt, para valer igual na Despensa e no Chat, ser testável sem LLM e custar zero. O catálogo do gerador de notas não serve como classificador, porque só tem alimentos. Um item recusado pelo porteiro e deixado de fora não conta como correção do OCR.

**Limitações.** Além do alcance da lista, o OCR foi treinado só com notas de supermercado sintéticas: numa nota de farmácia ou restaurante a leitura pode sair errada antes de o porteiro agir. A confirmação de item duvidoso é feita na tela de revisão, não em conversa.

## Limitações conhecidas

- **Falha de infraestrutura.** Banco fora do ar, LLM sem resposta ou estouro do limite de passos não derrubam o turno: `conversar` registra o erro no log e devolve uma mensagem fixa ("Não consegui atender agora"), com o nome da exceção no campo `erro`. As tools tratam só erros de regra (item inexistente, dado inválido); o resto sobe até aí.
- **Regra de "somar ao item existente" mora no prompt.** O agente de Inventário soma à quantidade quando já há item com o mesmo nome e unidade; o `POST /despensa/itens` da API não faz isso (cria outra linha). App e chat se comportam diferente, e a regra depende do modelo, sem normalização de nome ("Arroz" e "arroz"). A alternativa é uma função no serviço de despensa que as duas portas usem.
- **Regra de cruzamento mora no pacote dos agentes.** O casamento de ingredientes, "água e sal presumidos" e o cálculo da cobertura estão em `ferramentas/receitas.py`. Ao trocar o vocabulário pela TBCA (S2-10), vale mover isso para `src/rag`.

- **Filtros dependem do enriquecimento.** Tempo, categoria, culinária e nutrição por porção são preenchidos pela DAG `enriquecimento_receitas` (S2-10 a S2-12). Num banco sem enriquecimento, a busca com esses filtros volta vazia, o agente repete sem eles e avisa qual não pôde aplicar, e as receitas saem sem números.
- **Cruzamento aproximado.** Casa por texto nos dois sentidos ("chicken breast" cobre "chicken") e descarta derivados por uma lista de palavras (leite não cobre leite de amêndoas). A lista não cobre todos os casos, e sinônimos não são reconhecidos ("wheat flour" não cobre "all purpose flour"). Ver a [avaliação](avaliacao-agentes.md).
- **Pedido misto.** Quando os dois especialistas atuam, o texto do Inventário é montado por código a partir das ferramentas. Se ele não alterar nada, o usuário precisa pedir em outra mensagem.
- **A tradução da despensa depende do modelo.** Se ele traduzir mal um item, a receita aparece com ingrediente faltando que o usuário tem.
- **Custo.** Cada pedido de receita pode fazer até 5 chamadas de `cruzar_com_despensa` e `ver_receita` devolve o modo de preparo inteiro; estão no custo medido na [avaliação](avaliacao-agentes.md).
- **Re-rank sem ganho medido.** O cross-encoder está ligado, mas empatou com a busca híbrida nas 30 consultas ([`avaliacao-busca.md`](avaliacao-busca.md)).
- **Porteiro por lista de termos.** Produto fora da lista, abreviação incomum ou erro de mais de uma letra passam; o usuário decide na revisão. O `nota_id` do pedido de chat continua sem uso.
- **Latência.** Um pedido de receitas faz de 4 a 8 chamadas ao LLM no especialista e mais uma para montar as receitas; a resposta é síncrona e leva em média 16 s ([medição](avaliacao-agentes.md)).
- **Contexto do modelo em processo.** Reiniciar a API apaga a memória do LangGraph. O transcript do usuário fica no PostgreSQL e é carregado pelo app, mas não entra novamente no contexto do modelo; isso evita reutilizar histórico antigo como prompt e ampliar o consumo de tokens.
- **Sem vencimento.** Decisão de 06/12: o app não registra validade (a nota fiscal não traz essa data, e o cadastro manual foi retirado das telas). A coluna `validade` e o `GET /despensa/vencimentos` continuam na API, sem uso. Avisar o que está para vencer fica como trabalho futuro.
- **Um turno, um plano.** O supervisor não reavalia o plano no meio do turno: se um especialista falhar, o seguinte ainda roda.

## Como rodar

```bash
cd src/agents
pip install -r requirements-dev.txt
TEST_DATABASE_URL=postgresql://postgres:senha@127.0.0.1:5432/postgres pytest -rs
```

Sem `TEST_DATABASE_URL` os testes com banco são pulados. Os agentes importam `src/api` e `src/rag` pelo `pythonpath`. A API, com `AGENTES_LIGADOS=1`, importa os agentes, então o ambiente dela precisa das dependências das três pastas (a imagem da S3-08 junta tudo).

API com o chat real, a partir de `src/api`, com `DATABASE_URL` e as chaves do `.env` no ambiente:

```bash
AGENTES_LIGADOS=1 PYTHONPATH=.:../agents:../rag uvicorn app.main:app --port 8000
``` Para usar o agente de Receitas de verdade é preciso o banco de receitas carregado (`src/rag`) e o modelo de embeddings (`src/rag/requirements-embeddings.txt`); o `codificar` carrega o MiniLM na primeira busca.
