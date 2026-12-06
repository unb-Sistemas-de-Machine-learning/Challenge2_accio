# Diário DevOps do projeto

Para o Ângelo estudar depois e comparar com a teoria. Uma entrada por etapa fechada, escrita pelo Claude no `/fechar`.

## Mapa do ciclo DevOps neste projeto

O ciclo tem oito fases em laço: **Plan → Code → Build → Test → Release → Deploy → Operate → Monitor** (e volta ao Plan com o que o Monitor mostrou).

| Fase | O que é | Onde aparece aqui |
|---|---|---|
| Plan | Decidir o que fazer e em que ordem | GitHub Project, issues com "Depende de", sprints, `pipeline.md`, Docs |
| Code | Escrever e revisar código em equipe | Branch por issue, PR com template, uma aprovação, ruff |
| Build | Transformar código em artefato executável | Imagens Docker, `docker compose`, build no GitHub Actions |
| Test | Verificar automaticamente antes de juntar | pytest, Postgres no CI, testes de contrato, avaliação dos modelos |
| Release | Empacotar uma versão identificável | Tag do commit nas imagens, tag `v1.0.0`, versões do dataset e dos pesos |
| Deploy | Colocar a versão no ambiente | ECR + EC2 com Compose, deploy manual pelo Actions |
| Operate | Manter rodando com custo e segurança | Desligamento agendado, alarme de orçamento, segredos no GitHub Secrets |
| Monitor | Observar e voltar com aprendizado | LangFuse, painel do Airflow, DAG `qualidade_ocr`, métricas no Docs |

MLOps soma ao ciclo: **versionar dados e modelos** (dataset sintético v1, v2; pesos do OCR), **medir o modelo** como se mede código (acerto por campo) e **retreinar** quando o monitoramento mostra queda (DAG 4).

## Formato de cada entrada

```
### AAAA-MM-DD · <código da issue> · <título curto>
- Fase(s) DevOps: <Plan | Code | Build | Test | Release | Deploy | Operate | Monitor>
- O que fizemos: <2 a 4 linhas, concretas>
- Por quê assim: <a razão principal, incluindo restrição de prazo ou custo>
- Como o mercado costuma fazer: <a prática "de livro" ou de empresa grande, e a diferença para o nosso caso>
- Para estudar: <1 a 3 tópicos com o nome certo, para buscar depois>
- Arquivos: <caminhos principais>
- PR: <link ou número>
```

## Entradas

### 2026-11-22 · S1-01 · Organização do repositório e do GitHub Project
- Fase(s) DevOps: Plan, Code
- O que fizemos: estrutura de pastas por camada em `src/`, README por pasta, templates de issue e de PR, `.gitignore` com segredos, dados reais, datasets e pesos fora do Git; GitHub Project com três iterações de uma semana e issues com dependências.
- Por quê assim: com cinco pessoas e pouco tempo, o gargalo é coordenação. Issue com "Depende de" e PR com checklist tornam o fluxo explícito sem reunião.
- Como o mercado costuma fazer: o mesmo, mais regras de proteção de branch (PR obrigatório, CI verde obrigatório, CODEOWNERS por pasta) e automações do board (mover o card quando o PR abre ou fecha).
- Para estudar: trunk-based development com feature branches curtas; branch protection rules e rulesets do GitHub; CODEOWNERS; Definition of Done.
- Arquivos: `README.md`, `.gitignore`, `.github/ISSUE_TEMPLATE/`, `.github/pull_request_template.md`, `src/*/README.md`
- PR: commit inicial na main

### 2026-11-29 · S1-02 · Ambiente local com Docker Compose, /health com banco e CI v0
- Fase(s) DevOps: Plan, Code, Build, Test
- O que fizemos: Compose com Postgres 16 + pgvector e API FastAPI; healthcheck no banco e `depends_on: service_healthy` na API; `/health` que executa `SELECT 1` e responde 503 sem banco; Dockerfile com cache de camadas e usuário não root; CI v0 (ruff, pytest, gitleaks); modelo de branches `chore/geral` e `feature/*` → `develop` (padrão) → `main`, com ruleset bloqueando force push e exigindo PR.
- Por quê assim: o banco demora a aceitar conexões, então a API espera o healthcheck; um `/health` que não olha o banco mente para o Docker e para o deploy. `develop` como branch padrão faz o `Closes #n` fechar a issue e mantém o Project atualizado. A CI nasceu junto com o primeiro código (shift-left) para proteger as branches desde o início.
- Como o mercado costuma fazer: igual, com liveness e readiness como probes separadas, migrações no start, imagens publicadas em registry e checks obrigatórios no ruleset. Nós ainda não exigimos os checks da CI no ruleset e não publicamos imagem (entra na S3-10).
- Para estudar: Docker multi-stage e cache de camadas; healthcheck vs. readiness/liveness probe; `depends_on` com `condition`; GitFlow vs. trunk-based; rulesets e required status checks; shift-left; gitleaks.
- Arquivos: `compose.yaml`, `src/api/Dockerfile`, `.dockerignore`, `.env.example`, `src/infra/db/init/01-extensoes.sql`, `src/api/app/`, `.github/workflows/ci.yml`, `docs/ambiente-docker.md`, `docs/banco-de-dados.md`
- PR: #42 (mergeado em 29/11)

### 2026-11-30 · S1-10 · Esquema do OCR e gerador de notas sintéticas
- Fase(s) DevOps: Plan, Code, Test, Build (job do OCR na CI)
- O que fizemos: esquema Pydantic da nota (data, itens, chave de acesso); catálogo de 185 produtos-base expandido em ~5,4 mil descrições; gerador de conteúdo com semente fixa; composição do cupom em 3 layouts de NFC-e, desenho com fontes livres versionadas, degradação como foto de celular; comando de lote que grava imagens, `metadata.jsonl` (formato do Donut) e manifesto com hash. 70 testes; novo job `OCR (lint e testes)` na CI.
- Por quê assim: o dataset sintético é a base do treino e precisa ser **reprodutível** (mesma semente, mesmas notas) e **auditável**; por isso catálogo uma vez + sorteio por código, e não um LLM por nota. Cada nota depende só da própria semente, então o lote roda em paralelo e dá o mesmo resultado com 1 ou N processos. Os layouts vieram da estrutura de notas reais, sem copiar conteúdo, para o teste real continuar independente do treino.
- Como o mercado costuma fazer: dados de treino são versionados e rastreáveis (DVC, Hugging Face Datasets), com *data cards* e testes de qualidade de dados; geradores sintéticos costumam usar bibliotecas como Augraphy e validar a distribuição contra uma amostra real. Nós versionamos o código e o manifesto, e o arquivo do dataset fica para a S2-02.
- Para estudar: geração de dados sintéticos e domain gap; data leakage entre treino e teste; determinismo e sementes (`random.Random`, `numpy.random.Generator`); `ProcessPoolExecutor`; formato `metadata.jsonl` do ImageFolder do Hugging Face; minimização de dados (LGPD).
- Arquivos: `src/ocr/gerador/` (esquema, catalogo, conteudo, cupom, desenho, degradacao, lote), `src/ocr/tests/`, `src/ocr/requirements*.txt`, `.github/workflows/ci.yml`, `docs/ocr-esquema.md`, `docs/ocr-catalogo.md`, `docs/ocr-gerador.md`
- PR: a abrir (`feature/ocr` → `develop`, `Closes #11`)

### 2026-12-05 · Autenticação própria · Contas e dados isolados
- Fase(s) DevOps: Plan, Code, Test
- O que fizemos: adicionamos cadastro/login na API com hash Argon2id e JWT HS256 de uma hora; cada conta tem despensa, notas e perfil isolados. A migração 003 atribui os dados legados a uma conta inicial inativa, que é ativada por comando. O app salva o token no Expo SecureStore e protege as rotas privadas.
- Por quê assim: o grupo escolheu não depender do Cognito, evitando serviço gerenciado e mantendo custo zero no MVP. A chave JWT fica em variável de ambiente; HTTPS é obrigatório antes de expor a API.
- Como o mercado costuma fazer: aplicações usam provedores OIDC gerenciados ou um serviço próprio com armazenamento seguro de senhas, sessões curtas e isolamento validado no servidor. Neste MVP não há recuperação de senha, limitação de tentativas nem renovação do token.
- Para estudar: Argon2id e armazenamento de senha; JWT Bearer e expiração; autorização por proprietário; migrações de dados legados; TLS/HTTPS.
- Arquivos: `src/api/app/seguranca.py`, `src/api/app/routers/auth.py`, `src/api/app/servicos/contas.py`, `src/api/migrations/003_contas_e_dados_por_usuario.sql`, `src/app/src/auth/`, `docs/api-contrato.md`, `docs/api-esquema.md`
- PR: nenhum; alterações locais em `feat/app`. API: 106 passaram e 2 falharam em testes preexistentes de validade; 14 testes focados passaram. App: lint e `npx tsc --noEmit` passaram.
