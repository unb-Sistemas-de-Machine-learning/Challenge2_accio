# Como rodar

Pré-requisitos: Docker com Docker Compose. Para rodar os testes fora do contêiner: Python 3.11.

## Subir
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

## Airflow (opcional)
Fica num perfil do Compose e só sobe quando você pede. O Docker precisa de **pelo menos 4 GB de memória**. Quem tem menos trabalha sem ele, com os dados já carregados.

**Uma vez:** preencha no `.env` as variáveis `AIRFLOW_*`; o [`.env.example`](../.env.example) mostra como gerar cada senha e chave. Se o seu `.env` é antigo, copie essas linhas para ele. No Linux, use em `AIRFLOW_UID` o resultado de `id -u`.

**Ligar:**
```bash
docker compose --profile airflow up -d --build --wait
```
Painel em http://localhost:8080, com `AIRFLOW_ADMIN_USER` e `AIRFLOW_ADMIN_PASSWORD`. A DAG `exemplo_contar_receitas` começa pausada: ative-a e clique em *Trigger*. Ela exige as receitas carregadas ([como carregar](../src/rag/README.md)).

**Desligar só o Airflow** (banco e API continuam no ar):
```bash
docker compose stop airflow-apiserver airflow-scheduler airflow-dag-processor
```
Detalhes em [docs/airflow.md](airflow.md).

## Derrubar
```bash
docker compose down
```
Para os contêineres e **mantém os dados** do banco no volume `pgdata`. Se o Airflow foi ligado, use `docker compose --profile airflow down`, que remove também os contêineres dele.

## Limpar tudo
```bash
docker compose down -v
```
Remove também o volume: **apaga o banco** (com `--profile airflow`, também os logs do Airflow, e o banco dele vai junto). Use para recomeçar do zero (as extensões são recriadas na próxima subida).

## Acessar o banco
```bash
docker compose exec db psql -U despensa -d despensa
```

## Porta 5432 ocupada
Se você já tem um PostgreSQL na máquina, defina outra porta no seu `.env`:
```
POSTGRES_HOST_PORT=5433
```

## Testes e lint da API
```bash
cd src/api
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
ruff check . && ruff format --check . && pytest
```

Mais detalhes sobre o ambiente em [docs/ambiente-docker.md](ambiente-docker.md) e sobre o banco em [docs/banco-de-dados.md](banco-de-dados.md).

Quem não consegue rodar tudo na própria máquina usa respostas simuladas conforme o contrato OpenAPI.

## App no celular ou na web

```bash
cd src/app && npm ci
EXPO_PUBLIC_API_URL=http://<IP do computador>:8000 npx expo start   # Expo Go
npm run web                                                          # navegador
```

Detalhes em [App](app.md).

## Como o código entra

- Uma branch por frente (`feature/ocr`, `feature/agentes`, `feature/airflow`,
  `feature/rag`, `feature/api`, `feature/app`) e `chore/geral` para a infraestrutura.
- Pull request para a `develop`, com a integração contínua verde. Nada direto na `main`
  nem na `develop`.
- Commits no formato `tipo(recurso): Descrição. Issue associada: S1-02.`

## Regras de segurança

- Segredos só no `.env` e em GitHub Secrets. Nunca no Git.
- Notas fiscais reais nunca vão para o Git: ficam fora do repositório.
- O dataset sintético e os pesos do OCR ficam fora do Git, versionados
  ([como](ocr-artefatos.md)).
