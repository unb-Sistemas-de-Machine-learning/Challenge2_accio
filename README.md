# Gestor de Despensa

App mobile em que o usuário fotografa a notinha do supermercado, um modelo de OCR treinado pelo grupo lê os itens e a despensa é atualizada. Um chat com agentes sugere receitas com o que há em casa e dá orientação de qualidade de vida (calorias, gordura, açúcar, tipo de refeição, tempo de preparo).

Projeto da disciplina Tópicos Especiais em Engenharia de Software (UnB), Challenge 2, tema qualidade de vida. **Entrega final: 07/12/2026.**

> O app apoia a decisão do usuário. Ele **não** é aconselhamento nutricional nem garantia de segurança alimentar.

## Perfis
- **Prático:** foco em tempo e ingredientes, esconde números.
- **Nutrição:** mostra e filtra por calorias, gordura e açúcar.

## Arquitetura (5 camadas)

| Camada | Tecnologia | Pasta |
|---|---|---|
| App | React Native com Expo | [src/app](src/app) |
| API | FastAPI, contrato OpenAPI | [src/api](src/api) |
| OCR | Donut com LoRA (imagem para JSON) | [src/ocr](src/ocr) |
| Agentes | LangGraph (supervisor, Inventário e Receitas) | [src/agents](src/agents) |
| Dados | PostgreSQL com pgvector, busca híbrida e re-rank | [src/rag](src/rag) |
| Orquestração | Apache Airflow (4 DAGs) | [src/airflow](src/airflow) |
| Infra | Docker, GitHub Actions, Azure | [src/infra](src/infra) |

A decisão de cada camada, os riscos e as métricas ficam no documento técnico (Docs), que é a fonte da verdade. Não há relatório separado.

## Estrutura do repositório

```
.
├── src/
│   ├── api/       serviços FastAPI e contrato OpenAPI
│   ├── agents/    supervisor e agentes (LangGraph)
│   ├── ocr/       gerador de notas sintéticas, treino e avaliação do OCR
│   ├── rag/       embeddings, índices, busca híbrida (RRF) e re-rank
│   ├── airflow/   DAGs e funções das tarefas
│   ├── app/       app mobile (Expo)
│   └── infra/     Docker Compose, Dockerfiles, CI/CD, Azure
├── docs/          glossário e documentação de apoio
├── CLAUDE.md      instruções do assistente de programação em par
└── README.md
```

Cada pasta de `src/` tem seu próprio README com o que ela contém, as ferramentas e quem cuida dela.

## Como rodar

Pré-requisitos: Docker com Docker Compose. Para rodar os testes fora do contêiner: Python 3.11.

### Subir
```bash
cp .env.example .env
docker compose up -d --build
```
Confira que os dois serviços estão `healthy`:
```bash
docker compose ps
curl localhost:8000/health
```
Resposta esperada: `{"status":"ok","banco":"ok"}`. A documentação interativa da API fica em http://localhost:8000/docs.

### Airflow (opcional)
Fica num perfil do Compose e só sobe quando você pede. O Docker precisa de **pelo menos 4 GB de memória**. Quem tem menos trabalha sem ele, com os dados já carregados.

**Uma vez:** preencha no `.env` as variáveis `AIRFLOW_*`; o [`.env.example`](.env.example) mostra como gerar cada senha e chave. Se o seu `.env` é antigo, copie essas linhas para ele. No Linux, use em `AIRFLOW_UID` o resultado de `id -u`.

**Ligar:**
```bash
docker compose --profile airflow up -d --build --wait
```
Painel em http://localhost:8080, com `AIRFLOW_ADMIN_USER` e `AIRFLOW_ADMIN_PASSWORD`. A DAG `exemplo_contar_receitas` começa pausada: ative-a e clique em *Trigger*. Ela exige as receitas carregadas ([como carregar](src/rag/README.md)).

**Desligar só o Airflow** (banco e API continuam no ar):
```bash
docker compose stop airflow-apiserver airflow-scheduler airflow-dag-processor
```
Detalhes em [docs/airflow.md](docs/airflow.md).

### Derrubar
```bash
docker compose down
```
Para os contêineres e **mantém os dados** do banco no volume `pgdata`. Se o Airflow foi ligado, use `docker compose --profile airflow down`, que remove também os contêineres dele.

### Limpar tudo
```bash
docker compose down -v
```
Remove também o volume: **apaga o banco** (com `--profile airflow`, também os logs do Airflow, e o banco dele vai junto). Use para recomeçar do zero (as extensões são recriadas na próxima subida).

### Acessar o banco
```bash
docker compose exec db psql -U despensa -d despensa
```

### Porta 5432 ocupada
Se você já tem um PostgreSQL na máquina, defina outra porta no seu `.env`:
```
POSTGRES_HOST_PORT=5433
```

### Testes e lint da API
```bash
cd src/api
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
ruff check . && ruff format --check . && pytest
```

Mais detalhes sobre o ambiente em [docs/ambiente-docker.md](docs/ambiente-docker.md) e sobre o banco em [docs/banco-de-dados.md](docs/banco-de-dados.md).

Quem não consegue rodar tudo na própria máquina usa respostas simuladas conforme o contrato OpenAPI.

## Equipe e frentes

| Frente | Responsáveis (GitHub) |
|---|---|
| OCR | Matheus (`matheus-06`) e Ângelo |
| Multiagente | Pedro (`pedrossantoss`) e Ângelo |
| Engenharia de Dados | Yan (`yanrdgs-dev`) |
| App | Rodrigo (`Rodrigoatila09`) |
| DevOps, integração, arquitetura | Ângelo |

## Fluxo de código

1. **Uma issue, uma branch.** Nome da branch começa com o código da issue, por exemplo `s2-03-primeiro-finetuning`.
2. **Nada direto na `main`.** Todo código entra por pull request.
3. **Pull request** com descrição contendo `Closes #n` (n é o número da issue) e **uma aprovação** de um colega.
4. Veja "Depende de" na issue antes de começar. Se algo bloqueia, avise o grupo.
5. **Código congelado em 05/12.**

Commits curtos e no imperativo, por exemplo `Adiciona gerador de notas sintéticas`.

## Regras de segurança

- **Segredos** (chaves de API, credenciais) só em variáveis de ambiente e GitHub Secrets. Nunca no Git.
- **Notas fiscais reais** (imagens e rótulos) nunca vão para o Git nem para conversas. Ficam fora do repositório, com dados pessoais borrados.
- **Dataset sintético e pesos do OCR** ficam fora do Git, versionados em outro lugar (issue S2-02).

## Sprints

| Sprint | Período |
|---|---|
| S1 | 16 a 22/11 |
| S2 | 23 a 29/11 |
| S3 | 30/11 a 06/12 |

As aulas de segunda e quarta (14h às 16h) funcionam como checkpoints.
