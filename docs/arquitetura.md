# Arquitetura

![Arquitetura da VIMA: app em React Native, API em FastAPI, leitura de notas com Donut e LoRA, assistente com agentes de Inventário e de Receitas, busca híbrida e um único PostgreSQL alimentado pelo Airflow](assets/docs/vima-docs-arquitetura.png)

## Camadas

| Camada | O que faz | Tecnologia | Código |
|---|---|---|---|
| App | Despensa, envio e validação de nota, receitas, chat e perfil | React Native com Expo, no celular e na web | [`src/app`](../src/app) |
| API | Contrato, contas, despensa, notas e chat | FastAPI e OpenAPI | [`src/api`](../src/api) |
| Leitura de notas | Foto para JSON | Donut com LoRA | [`src/ocr`](../src/ocr) |
| Assistente | Entende o pedido e usa as ferramentas | LangGraph, LLM por API, LangFuse | [`src/agents`](../src/agents) |
| Dados | Armazenamento e busca de receitas | PostgreSQL com pgvector, tsvector e pg_trgm | [`src/rag`](../src/rag) |
| Pipelines | Carga e enriquecimento das receitas | Apache Airflow | [`src/airflow`](../src/airflow) |
| Infraestrutura | Contêineres, integração contínua e produção | Docker, GitHub Actions, Azure | [`src/infra`](../src/infra) |

## Decisões

| Decisão | Motivo |
|---|---|
| Ler a nota por OCR, sem QR Code nem SEFAZ | O modelo treinado pelo grupo é o centro do desafio. |
| Ajuste fino do Donut com LoRA, sem treinar do zero | Não há GPU local; o treino roda no Colab ou Kaggle. |
| Treino com notas sintéticas e teste com notas reais | Há controle do conteúdo e nenhum dado pessoal no treino. |
| Um único PostgreSQL | Despensa, receitas, texto e vetores no mesmo lugar, sem outro serviço para manter. |
| Supervisor e dois especialistas que não conversam entre si | Cada agente tem poucas ferramentas e é testável sozinho. |
| App e agentes usam os mesmos serviços | A regra de negócio é escrita uma vez. |
| Receitas do RecipeNLG Lite | Acervo grande e variado; está em inglês e tem licença não comercial. |
| Nutrição pela TACO, no lugar da TBCA | A TBCA só tem consulta pelo site, sem arquivo para baixar. |
| Uma VM na Azure com Docker Compose | Mesmo formato do ambiente local, com custo controlado. |

## Riscos e limitações

| Risco | Como tratamos | Detalhes |
|---|---|---|
| O OCR erra bem mais em foto real do que em nota sintética | Validação obrigatória item por item | [OCR](ocr-avaliacao.md) |
| O chat altera a despensa sem tela de confirmação | O agente só relata o que a ferramenta confirmou; a confirmação é trabalho futuro | [Agentes](agentes.md) |
| Ingrediente parecido contado como disponível | Regras que separam o derivado do alimento | [Agentes](avaliacao-agentes.md) |
| Julgamento das avaliações feito sem revisão humana independente | Declarado em cada avaliação | [Busca](avaliacao-busca.md) |
| Uma máquina só e cadastro aberto | Uso restrito aos períodos de teste | [Produção](deploy.md) |
