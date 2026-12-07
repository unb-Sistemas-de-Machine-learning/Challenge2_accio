# agents

Camada de **agentes**: o chat que sugere receitas com o que há na despensa.

## Arquitetura
Um **supervisor** com **dois especialistas independentes**:
- **Inventário:** cuida da despensa. A **leitura de nota é uma tool** dele, e ele faz o papel de **porteiro** (decide o que entra na despensa).
- **Receitas:** busca e sugere receitas usando a busca híbrida de `src/rag`.
- Os especialistas **não conversam entre si**. As **preferências de perfil** (prático ou nutrição) ficam no supervisor.

## O que há aqui
- `agentes/supervisor.py`: grafo do supervisor (plano ordenado, memória por conversa) e a função `conversar`.
- `agentes/inventario.py` e `agentes/receitas.py`: os dois especialistas.
- `agentes/ferramentas/`: tools, que chamam os serviços de `src/api` e a busca de `src/rag`, sem passar por HTTP.
- `agentes/prompts/`: prompts versionados, separados da lógica.
- `agentes/conversa.py`: chat no terminal para conversar com o grafo real (`PYTHONPATH=.:../api:../rag python -m agentes.conversa --ajuda`; roteiro em [`docs/agentes.md`](../../docs/agentes.md)).
- `avaliacao/conversas.json`: as 31 conversas do S1-09.
- `agentes/avaliar.py` e `avaliacao/`: roda essas conversas e mais 15 novas com o LLM real e mede acerto, custo e latência ([`docs/avaliacao-agentes.md`](../../docs/avaliacao-agentes.md)).
- `agentes/usuario.py`: lê o dono da despensa da configuração da execução (as tools nunca recebem o usuário do modelo).
- `agentes/receitas_citadas.py`: monta as receitas citadas no formato do contrato (números do acervo, tradução pelo LLM).
- `agentes/servico_de_chat.py`: o chat que a API expõe em `POST /chat` com `AGENTES_LIGADOS=1`.
- Ainda não: leitura de nota (S3-01), perfis e endpoint de chat (S3-02).

Desenho, decisões, medições e limitações em [`docs/agentes.md`](../../docs/agentes.md).

## Configuração e teste da conexão
Variáveis `LLM_*` e `LANGFUSE_*` no `.env` (modelo em `.env.example`). Detalhes e decisões em [`docs/agentes-llm.md`](../../docs/agentes-llm.md).

```bash
cd src/agents
pip install -r requirements-dev.txt
python -m agentes.teste_llm
```

## Ferramentas
- **LangGraph** para o grafo de agentes.
- LLM via **API** (o modelo treinado pelo grupo é o OCR, não o LLM).
- **LangFuse Cloud** (plano gratuito) para rastrear chamadas, latência e custo.
- pytest.

## Métricas
Acerto de roteamento, sucesso das tools, latência, custo e qualidade da resposta (a receita usa só ingredientes da despensa ou aponta o que falta).

## Frente
Multiagente (Pedro e Ângelo).

## Regras
- A chave do LLM só em variável de ambiente.
- Respostas devem deixar claro que o app apoia a decisão e não substitui orientação nutricional.
