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
# PyTorch só CPU: imagem muito menor; a VM não tem GPU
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

## 4. CD manual na VM Azure (`.github/workflows/deploy.yml`, S3-10)

Corte aceito em 04/12: sem registry. A VM clona o repo uma vez em `/opt/despensa`; o deploy faz checkout da tag e constrói a imagem lá mesmo.

```yaml
name: Deploy
on:
  workflow_dispatch:            # só quando alguém aperta o botão (a VM fica desalocada no resto do tempo)
    inputs:
      ref:
        description: Tag ou branch a publicar
        default: v1.0.0
      host:
        description: IP público da VM (muda a cada desalocação)
        required: true

permissions:
  contents: read

concurrency:                    # nunca dois deploys ao mesmo tempo
  group: deploy
  cancel-in-progress: false

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: producao       # permite exigir aprovação manual nas configurações do repo
    steps:
      - name: Chave SSH
        run: |
          install -m 700 -d ~/.ssh
          echo "${{ secrets.VM_SSH_KEY }}" > ~/.ssh/id_ed25519 && chmod 600 ~/.ssh/id_ed25519
          ssh-keyscan -H "${{ inputs.host }}" >> ~/.ssh/known_hosts
      - name: Atualizar e subir
        run: |
          ssh ${{ secrets.VM_USER }}@${{ inputs.host }} \
            "cd /opt/despensa && git fetch --tags --prune && git checkout --force ${{ inputs.ref }} \
             && docker compose -f compose.prod.yaml up -d --build --remove-orphans"
      - name: Teste de fumaça
        run: curl --fail --retry 10 --retry-delay 15 --retry-all-errors "http://${{ inputs.host }}:8000/health"
```
O `.env` de produção é criado à mão na VM e nunca passa pelo workflow. A porta 22 do NSG precisa aceitar o runner do GitHub durante o deploy (IPs variáveis): libere temporariamente ou rode o mesmo script por SSH do Mac.

## 5. Checklist Azure (S3-11)
1. Assinatura Azure for Students: conferir saldo e **cota de vCPU** da região (família B).
2. Cost Management: **orçamento** com alerta por e-mail (por exemplo 25%, 50% e 80% do valor reservado para o projeto).
3. Grupo de recursos único (`rg-despensa`), para apagar tudo de uma vez no fim.
4. VM: Ubuntu 24.04 LTS, `Standard_B2ms` (2 vCPU, 8 GB, D11), disco de 30 GB, autenticação só por chave SSH; *cloud-init* instala Docker e o plugin do Compose.
5. NSG: porta 22 só do seu IP; 8000 aberta só durante testes e demo.
6. **Auto-shutdown** às 23h (na própria VM) e **desalocar** (`az vm deallocate` ou Stop no portal) quando não estiver em uso; desligar pelo sistema operacional continua cobrando.
7. `/opt/despensa`: clone do repo, `compose.prod.yaml` (API + Postgres) e `.env` criado na máquina.
8. Dados: `pg_dump` local das receitas enriquecidas → `pg_restore` na VM.
9. README de deploy: ligar, pegar o IP, rodar o workflow, testar, desalocar.
