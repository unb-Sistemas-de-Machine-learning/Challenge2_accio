# Ambiente local com Docker

Todos os integrantes usam Docker para que o ambiente seja o mesmo em Mac, Linux e Windows. O Compose descreve os serviços em [`compose.yaml`](../compose.yaml), na raiz, para que `docker compose up` funcione sem parâmetros.

## Serviços

| Serviço | Imagem | Função | Porta |
|---|---|---|---|
| `db` | `pgvector/pgvector:pg16` | PostgreSQL com pgvector, pg_trgm e tsvector | 5432 (só `127.0.0.1`) |
| `api` | construída de [`src/api/Dockerfile`](../src/api/Dockerfile) | FastAPI | 8000 |

O perfil `airflow` acrescenta os serviços do Airflow, descritos em [airflow.md](airflow.md).

## Decisões e motivos

- **Ordem de subida garantida.** O banco leva alguns segundos para aceitar conexões. O `db` tem um healthcheck (`pg_isready`) e a `api` declara `depends_on` com `condition: service_healthy`, então ela só inicia com o banco pronto.
- **Dados fora do contêiner.** O volume nomeado `pgdata` guarda o banco. Contêineres são descartáveis; os dados não. `docker compose down` preserva; `down -v` apaga.
- **Extensões na primeira subida.** Scripts de `src/infra/db/init/` rodam apenas quando o volume está vazio e criam `vector` e `pg_trgm`. O esquema das tabelas virá por migrações (S1-04), não por esses scripts.
- **Segredos fora do Git.** Usuário, senha e nome do banco vêm do `.env` (ignorado pelo Git). O modelo, sem segredos reais, é o `.env.example`.
- **Banco acessível só da própria máquina.** A porta do banco é publicada em `127.0.0.1`, não na rede local.
- **Porta configurável.** `POSTGRES_HOST_PORT` (padrão 5432) permite conviver com um PostgreSQL já instalado na máquina.
- **Cache de camadas no Dockerfile.** O `requirements.txt` é copiado antes do código, então o `pip install` só roda de novo quando as dependências mudam.
- **Usuário sem privilégios.** O processo da API roda como `appuser`, não como root.
- **`.dockerignore`.** Impede que `.env`, `.git`, dados, pesos e notas reais entrem na imagem.

## Healthcheck da API

`GET /health` executa `SELECT 1` no banco.

| Situação | Resposta |
|---|---|
| Banco disponível | `200` `{"status":"ok","banco":"ok"}` |
| Banco indisponível | `503` `{"status":"erro","banco":"indisponivel"}` |

O mesmo endpoint serve ao healthcheck do Docker, à CI e ao teste de fumaça do deploy.

## Limitações conhecidas

- O Airflow só foi testado em Linux (ver [airflow.md](airflow.md)).
- O Compose é de desenvolvimento. O de deploy na AWS será definido na S3-08.

## Sem Docker Desktop (Docker CLI com Podman)

Em máquinas que não permitem o Docker Desktop, o mesmo `compose.yaml` roda com o
Docker CLI e o Podman como motor. No macOS:

```bash
brew install docker docker-compose podman
podman machine init
podman machine set --cpus 4 --memory 6144
podman machine start
docker context create podman --docker "host=unix://$(podman machine inspect --format '{{.ConnectionInfo.PodmanSocket.Path}}')"
docker context use podman
```

O `docker compose` do Homebrew precisa de `"cliPluginsExtraDirs": ["/opt/homebrew/lib/docker/cli-plugins"]`
em `~/.docker/config.json`. Depois de reiniciar o computador, rode `podman machine start`.
Até agora só o serviço `db` foi testado com o Podman.

## Cópia das receitas

Carregar e enriquecer as receitas custa tempo e chamadas ao LLM (cerca de 9 minutos na
última execução). A cópia guarda só as tabelas de receitas, sem contas nem despensa,
em `data/backup/`, que fica fora do Git.

```bash
mkdir -p data/backup
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -t receitas -t alimentos_nutricao -t mapa_ingredientes -t classificacao_receitas' > data/backup/receitas.dump
```

Para restaurar num banco novo (as extensões `vector` e `pg_trgm` já são criadas na
primeira subida):

```bash
docker compose exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner --no-privileges --exit-on-error' < data/backup/receitas.dump
```
