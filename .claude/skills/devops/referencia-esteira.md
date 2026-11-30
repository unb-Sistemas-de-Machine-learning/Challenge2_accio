# Referência da esteira (esqueletos)

Pontos de partida, não arquivos finais. Os comentários dos esqueletos são só para você: **não os copie** para o repo; explique na conversa. Antes de usar: confira a versão atual de cada imagem e action (Docker Hub e GitHub Marketplace), ajuste nomes de pastas ao que existir no repo e mantenha os comentários didáticos.

## 1. Docker Compose local (S1-02)

`compose.yaml` na raiz (ou em `src/infra/`, chamado com `-f`; decidir com o Ângelo):

```yaml
# Compose = "receita" de vários contêineres que sobem juntos com um comando.
services:
  db:
    image: pgvector/pgvector:pg16        # Postgres oficial + extensão pgvector já instalada
    environment:
      POSTGRES_USER: ${POSTGRES_USER}    # valores vêm do .env (nunca versionado)
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    ports: ["5432:5432"]
    volumes:
      - pgdata:/var/lib/postgresql/data  # volume nomeado: os dados sobrevivem ao "down"
      - ./src/infra/db/init:/docker-entrypoint-initdb.d:ro  # roda só no 1º start (CREATE EXTENSION)
    healthcheck:                         # a API só sobe quando o banco aceita conexão
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
      interval: 5s
      timeout: 3s
      retries: 10

  api:
    build: { context: ., dockerfile: src/api/Dockerfile }
    env_file: .env
    environment:
      DATABASE_URL: postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}  # "db" é o nome do serviço na rede do Compose
    ports: ["8000:8000"]
    depends_on:
      db: { condition: service_healthy }

  # airflow: entra com "profiles: [airflow]" na S1-07 (só sobe com --profile airflow)

volumes:
  pgdata:
```

`src/infra/db/init/01-extensoes.sql`:
```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
```
Atenção: scripts em `docker-entrypoint-initdb.d` só rodam com o volume vazio. Esquema de tabelas vai nas migrações (S1-04), não aqui.

Comandos para o README: `docker compose up -d --build`, `docker compose ps`, `docker compose logs -f api`, `docker compose down` (mantém dados), `docker compose down -v` (apaga o banco; avisar antes).

## 2. CI v0/v1 (`.github/workflows/ci.yml`)

```yaml
name: CI
on:
  pull_request:                 # roda em todo PR...
  push:
    branches: [main, develop]   # ...e depois do merge, para provar que a main continua verde

concurrency:                    # um novo push na mesma branch cancela a execução antiga
  group: ci-${{ github.ref }}
  cancel-in-progress: true

permissions:
  contents: read                # mínimo privilégio: o token do workflow só lê o repo

jobs:
  python:
    runs-on: ubuntu-latest
    services:                   # contêiner auxiliar que vive durante o job (banco de teste)
      db:
        image: pgvector/pgvector:pg16
        env:
          POSTGRES_USER: test
          POSTGRES_PASSWORD: test
          POSTGRES_DB: test
        ports: ["5432:5432"]
        options: >-
          --health-cmd "pg_isready -U test"
          --health-interval 5s --health-timeout 3s --health-retries 10
    env:
      DATABASE_URL: postgresql://test:test@localhost:5432/test
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
          cache: pip
      - run: pip install -r requirements-dev.txt   # ajustar ao arquivo de dependências decidido
      - run: ruff check .
      - run: ruff format --check .
      - run: pytest -q

  segredos:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }  # histórico completo: procura segredo em commits antigos também
      # Opção sem licença para repo de organização: rodar o gitleaks em contêiner
      - run: docker run --rm -v "$PWD:/repo" zricethezav/gitleaks:latest detect --source /repo -v

  build-api:                     # CI v1: pega Dockerfile quebrado antes do merge
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: docker compose config -q   # valida a sintaxe do Compose (precisa de um .env de exemplo)
      - run: docker build -f src/api/Dockerfile -t api:ci .
```
Para `docker compose config` no CI, copie o exemplo antes: `cp .env.example .env`.

CI v2 (app), com filtro de caminho por job:
```yaml
  mudancas:
    runs-on: ubuntu-latest
    outputs:
      app: ${{ steps.f.outputs.app }}
    steps:
      - uses: actions/checkout@v4
      - uses: dorny/paths-filter@v3
        id: f
        with:
          filters: |
            app:
              - 'src/app/**'
  app:
    needs: mudancas
    if: needs.mudancas.outputs.app == 'true'
    runs-on: ubuntu-latest
    defaults: { run: { working-directory: src/app } }
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 20, cache: npm, cache-dependency-path: src/app/package-lock.json }
      - run: npm ci
      - run: npx tsc --noEmit
```

## 3. Dockerfile da API (S3-08)

```dockerfile
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
# PyTorch só CPU: imagem muito menor; a EC2 não tem GPU
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
# Dependências antes do código: a camada fica em cache enquanto o requirements não muda
COPY src/api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ ./src/
RUN useradd -m appuser
USER appuser
EXPOSE 8000
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## 4. CD v1: build e push no ECR (`.github/workflows/cd.yml`)

```yaml
name: CD
on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  id-token: write               # necessário para o OIDC (o GitHub emite um token que a AWS aceita)

jobs:
  imagem:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: ${{ secrets.AWS_ROLE_ARN }}   # papel IAM que confia no repo; sem chave fixa
          aws-region: ${{ secrets.AWS_REGION }}
      - id: ecr
        uses: aws-actions/amazon-ecr-login@v2
      - name: Build e push
        env:
          REGISTRY: ${{ steps.ecr.outputs.registry }}
          REPO: ${{ secrets.ECR_REPOSITORY }}
        run: |
          docker build -f src/api/Dockerfile -t $REGISTRY/$REPO:${{ github.sha }} -t $REGISTRY/$REPO:latest .
          docker push --all-tags $REGISTRY/$REPO
```

## 5. CD v2: deploy manual na EC2 via SSM

```yaml
  deploy:
    if: github.event_name == 'workflow_dispatch'   # só quando alguém aperta o botão
    needs: imagem
    runs-on: ubuntu-latest
    steps:
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: ${{ secrets.AWS_ROLE_ARN }}
          aws-region: ${{ secrets.AWS_REGION }}
      - name: Atualizar contêineres na EC2
        run: |
          aws ssm send-command \
            --instance-ids "${{ secrets.EC2_INSTANCE_ID }}" \
            --document-name "AWS-RunShellScript" \
            --parameters 'commands=["cd /opt/despensa && aws ecr get-login-password | docker login --username AWS --password-stdin ${{ secrets.ECR_REGISTRY }} && docker compose pull && docker compose up -d"]'
      - name: Teste de fumaça
        run: |
          sleep 30
          curl --fail --retry 5 --retry-delay 10 "http://${{ secrets.EC2_HOST }}:8000/health"
```
O IP muda a cada start sem Elastic IP: atualize o segredo `EC2_HOST` (ou passe como input do `workflow_dispatch`).

## 6. Checklist AWS (S3-11)
1. Budgets: alerta em US$ 1 e US$ 3.
2. IAM: provedor OIDC `token.actions.githubusercontent.com`; papel com condição `repo:unb-Sistemas-de-Machine-learning/Challenge2_accio:ref:refs/heads/main`; políticas: push no ECR e `ssm:SendCommand` na instância.
3. ECR: repositório + política de ciclo de vida (manter 3 imagens).
4. EC2: Amazon Linux 2023, 4 GB+ de RAM, gp3 20 a 30 GB, papel de instância com `AmazonSSMManagedInstanceCore` e leitura no ECR; *user data* instala Docker e o plugin do Compose.
5. Security Group: entrada só na 8000 (fechar depois da demo); sem porta 22.
6. `/opt/despensa/compose.yaml` de produção (API + Postgres) e `.env` criado na máquina.
7. Dados: `pg_dump` local das receitas enriquecidas → `pg_restore` na EC2.
8. EventBridge Scheduler: parar a instância às 23h.
9. README de deploy: ligar, pegar o IP, rodar o workflow, testar, desligar.
