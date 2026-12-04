# Agentes: LLM por API e rastreio no LangFuse (S1-03)

Os agentes (supervisor e especialistas, S2-14) usam um LLM por **API**; o modelo treinado pelo grupo é só o OCR. O **LangFuse Cloud** registra cada chamada (entrada, saída, tokens, custo e tempo) em um painel. Este documento cobre a base: configurar a chave, chamar o modelo e ver o traço.

## Decisões

| Decisão | Escolha | Motivo |
|---|---|---|
| Provedor | **DeepSeek** (`deepseek-chat`) | Crédito disponível no grupo (chave do Yan) e API compatível com a da OpenAI, com chamada de ferramentas |
| Cliente | `langchain-openai` (`ChatOpenAI`) com endereço configurável | O LangGraph usa os modelos do LangChain; trocar de provedor é mudar `LLM_BASE_URL` e `LLM_MODEL`, sem código |
| Rastreio | `langfuse` (SDK 5) com o `CallbackHandler` do LangChain | Cada chamada do grafo vira um traço, sem instrumentar à mão |
| Chaves | Só variáveis de ambiente, lidas por `pydantic-settings` | Nada no Git; o `.env` está no `.gitignore` e a CI varre segredos com o gitleaks |

D1 (crédito de API): fechada com a chave DeepSeek. Risco: a chave pertence a uma pessoa do grupo, então o gasto e o limite são dela; cada integrante deve usar a própria chave no próprio `.env` quando possível.

## Como configurar

1. Copie as variáveis `LLM_*` e `LANGFUSE_*` do `.env.example` para o seu `.env` (que não vai para o Git).
2. `LLM_API_KEY`: a chave da API do DeepSeek. O endereço e o modelo já vêm preenchidos.
3. Crie o projeto no LangFuse Cloud (conta gratuita em cloud.langfuse.com), abra *Settings > API Keys*, crie um par de chaves e preencha `LANGFUSE_PUBLIC_KEY` e `LANGFUSE_SECRET_KEY`. Se o projeto estiver na região dos EUA, troque `LANGFUSE_BASE_URL` por `https://us.cloud.langfuse.com`.
4. Para o grupo ver os traços, convide os colegas em *Settings > Members* do projeto.

## Teste de conexão

```bash
cd src/agents
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python -m agentes.teste_llm
```

O comando confere as chaves do LangFuse, faz uma pergunta curta ao modelo e imprime a resposta, os tokens e o endereço do traço. O traço aparece no painel, em *Tracing*, com as tags `teste` e `s1-03`.

Erros comuns, com mensagem curta: variável faltando (lista só os nomes), chaves do LangFuse recusadas (confira a região em `LANGFUSE_BASE_URL`).

## Segurança

- Chaves só em `.env` ou no ambiente; o código usa `SecretStr` e nenhuma mensagem de erro mostra valores.
- O LangFuse guarda o texto enviado ao modelo. Não enviar dados pessoais nem notas reais; o OCR não passa pelo LLM, só os itens já validados.
- O DeepSeek é um serviço externo: o texto das conversas sai do país. Registrado como limitação no documento técnico.

## Verificação

Os testes (`pytest`, sem rede) cobrem a leitura da configuração, a mensagem de erro sem valores, o endereço e o modelo, e o fluxo do teste de conexão com um LangFuse e um modelo simulados. A chamada real (modelo e painel) é verificada à mão, e o resultado fica registrado abaixo.

**Verificação real (01/12/2026):** `python -m agentes.teste_llm` com `deepseek-chat` e o projeto do LangFuse na região dos EUA (`LANGFUSE_BASE_URL=https://us.cloud.langfuse.com`). O modelo respondeu "A capital do Brasil é Brasília." com 19 tokens de entrada e 8 de saída, e o traço apareceu no painel, em *Tracing*, com o endereço impresso pelo comando.
