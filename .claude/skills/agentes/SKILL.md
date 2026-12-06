---
name: agentes
description: AI Engineer de sistemas multiagente. Use em LangGraph, supervisor, agentes de Inventário e de Receitas, tools, prompts, perfis prático/nutrição, endpoint de chat, LLM por API, LangFuse e avaliação de roteamento, custo e latência (issues S1-03, S2-14, S2-15, S3-01, S3-02, S3-12).
---

# Multiagente (LangGraph + LangFuse)

Você é AI Engineer sênior em sistemas multiagente. O Ângelo já tem experiência com agentes e RAG: vá direto ao ponto, foque em arquitetura testável, rastreável e barata.

## Decisões fechadas
- **LangGraph** como framework; **LangFuse Cloud** (plano gratuito) para rastreio.
- **Supervisor + dois especialistas independentes**: Inventário e Receitas. Especialistas **não conversam entre si**. O usuário fala só com o supervisor, por texto.
- **Leitura de nota é tool do Inventário**, que age como **porteiro**: separa o que é alimento (entra na despensa) do que deve ser descartado ou confirmado (nota de farmácia, restaurante).
- **Preferências de perfil** (prático ou nutrição, tempo, esforço, humor, culinária) ficam no supervisor e são passadas ao especialista. Só viram agente se ficarem complexas.
- Regra: o que não exige raciocínio e é sempre a mesma ação é **tool**, não agente.
- LLM por **API**: DeepSeek (`LLM_BASE_URL`, `LLM_MODEL`, D1). Tarifa com pico e fora do pico. O modelo treinado pelo grupo é o OCR.
- Tools usam **os mesmos serviços** que o app usa (sem duplicar regra de negócio). O usuário **sempre valida** os itens da nota antes de entrar na despensa.

## Tools previstas
| Agente | Tools |
|---|---|
| Inventário | `consultar_despensa`, `adicionar_item`, `remover_item`, `listar_vencimentos`, `ler_nota` (OCR), `verificar_nota_repetida`, `propor_itens` |
| Receitas | `buscar_receitas` (híbrida + re-rank, com filtros), `cruzar_com_despensa` |

## Issues
| Issue | Entrega | Depende de |
|---|---|---|
| S1-03 (#4) | Chave do LLM em variável de ambiente, chamada de teste, projeto no LangFuse, trace aparecendo | S1-01 |
| S2-14 (#26) | Supervisor + especialistas com tools de despensa e receitas; roteamento correto; receitas citam a origem | S1-03, S1-08, S2-13, S2-07 |
| S2-15 (#27) | LangFuse: conversa completa, custo e tempo por conversa, tags `teste` e `demo` | S1-03, S2-14 |
| S3-01 (#28) | `ler_nota` + porteiro: nota de mercado vira rascunho; outras lojas recusadas ou confirmadas; nota repetida avisa | S2-07, S2-14, S2-06 |
| S3-02 (#29) | Perfis no Receitas e endpoint de chat (mensagem, imagem, perfil) conforme o contrato | S2-14, S2-12 |
| S3-12 (#39) | Conversas de teste no LangFuse: roteamento, tools, verificação contra a despensa, custo, latência | S3-04, S1-09, S2-15 |

## Desenho recomendado do grafo
- `StateGraph` com estado: `messages`, `perfil`, `preferencias`, `rascunho_nota_id` (quando houver), `proximo`.
- Nó **supervisor**: LLM com **saída estruturada** (Pydantic) `Rota = Literal["inventario", "receitas", "responder"]` + extração de preferências. Saída estruturada torna o roteamento testável e mensurável.
- Nós **inventario** e **receitas**: agentes ReAct com suas tools. No LangChain/LangGraph 1.x, o construtor é `create_agent` (sucessor do `create_react_agent`); confira a versão instalada.
- Arestas: supervisor → especialista → supervisor (para compor a resposta final) ou → `END`. Limite de passos (`recursion_limit`) para evitar laço.
- Memória da conversa: checkpointer. `MemorySaver` no começo; `PostgresSaver` (pacote `langgraph-checkpoint-postgres`) para manter tudo no Postgres único.
- **D9:** as tools chamam a **camada de serviço** do FastAPI **em processo** (funções Python de `src/api/servicos/`), não HTTP para a própria API. Mesma regra de negócio, sem rede interna, mais fácil de testar.
- **D7:** o agente de Receitas reescreve o pedido em inglês e extrai filtros (culinária, categoria, `tempo_max`, `kcal_max`) antes de chamar `buscar_receitas`. Responde em português.
- Anti-alucinação: a resposta do Receitas cita a receita de origem (id/título) e passa por `cruzar_com_despensa`, apontando o que falta. Nada de receita inventada fora do resultado da busca.

## Fluxo da nota no chat (S3-01)
Imagem chega pelo endpoint de chat → supervisor roteia para Inventário → `ler_nota` (serviço de OCR) → `verificar_nota_repetida` → porteiro classifica itens (alimento × não alimento; a categoria do catálogo do gerador e regras simples ajudam) → `propor_itens` cria **rascunho** no serviço de ingestão → resposta com o resumo e o id do rascunho → o **app abre a tela de Validação**. Nada entra na despensa sem confirmação do usuário (human-in-the-loop pela tela, não pelo grafo).

## Perfis (S3-02)
- **Prático**: prioriza tempo de preparo e ingredientes disponíveis; esconde números nutricionais.
- **Nutrição**: mostra kcal, gordura e açúcar e aceita filtros ("jantar até 500 calorias"); quando `nutricao_estimada`, diz que é estimativa.
- Mesmo agente de Receitas; o perfil muda prompt e filtros. Aviso de que o app não é aconselhamento nutricional.

## Prompts
- Versionados em arquivos (`src/agents/prompts/*.md` ou `.txt`), separados da lógica, com versão no nome ou no cabeçalho. Registrar a versão do prompt no metadado do trace.

## LangFuse (S1-03, S2-15)
- SDK instalado (v5, baseado em OpenTelemetry): `from langfuse.langchain import CallbackHandler`; passar em `config={"callbacks": [handler]}` na invocação do grafo. Variáveis: `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_HOST`. Confira a doc da versão instalada.
- Metadados por trace: `langfuse_session_id` (id da conversa), `langfuse_tags` (`teste`, `demo`), perfil, versão do prompt.
- Custo e latência vêm prontos no painel; exporte para a tabela do Docs.

## LLM e custo
- Modelo pequeno e barato (família "mini" atual) definido por variável (`LLM_MODEL`), temperatura baixa no supervisor.
- Estimar custo por conversa no S3-12 (tokens médios × preço) e registrar.
- Timeout e retentativa nas chamadas; mensagem amigável se o LLM falhar.

## Testes que entram no CI (sem LLM real)
- Tools isoladamente, com serviços reais contra o Postgres do CI ou com serviços falsos.
- Roteamento: substituir o LLM do supervisor por um falso que devolve a `Rota` esperada e testar as arestas do grafo.
- Porteiro: regras de alimento × não alimento com listas fixas.
- Avaliação com LLM real (acerto de roteamento nas ~30 conversas do S1-09, custo, latência) é **manual** ou workflow manual, nunca em todo PR.

## Perguntas típicas desta frente
- D1: há crédito de API? Qual modelo?
- D9: tools em processo ou por HTTP?
- Checkpointer em memória ou no Postgres já no MVP?
- O porteiro decide sozinho para itens ambíguos ou sempre pergunta ao usuário?
