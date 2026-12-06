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

### 2026-12-01 · S2-01 · Dataset sintético v1 com divisão e verificação de vazamento
- Fase(s) DevOps: Plan, Code, Test, Build
- O que fizemos: comando `gerador.dataset` que gera treino, validação e teste em faixas de sementes separadas (1M, 2M, 3M), escolhe sementes que não repetem chave de acesso nem lista de itens já vistas, e depois verifica no disco ids, sementes, hash das imagens, chaves e itens entre as divisões. Perfis de degradação (leve, médio, forte) e formato 9:16 em opt-in. `dataset.json` registra versão, commit e hash do manifesto. v1: 2.000 / 250 / 250 notas.
- Por quê assim: nota sintética também vaza (mesmo conteúdo com sementes diferentes), e um teste inflado engana a decisão do modelo. A verificação lê os arquivos, não a memória, para pegar erro de geração. Perfis entram opt-in para as sementes da R3 continuarem gerando as mesmas notas (comparável byte a byte), e o dataset registra o commit para ser rastreável.
- Como o mercado costuma fazer: data versioning (DVC, Hugging Face Datasets) com data card, checagem de duplicatas e vazamento no pipeline, e dataset publicado imutável por versão. Falta a S2-02 (onde guardar e como baixar).
- Para estudar: data leakage e deduplicação; split determinístico por hash ou semente; imutabilidade e rastreabilidade de artefatos (hash, commit); domain randomization.
- Arquivos: `src/ocr/gerador/dataset.py`, `perfis.py`, `degradacao.py`, `lote.py`, `src/ocr/tests/test_dataset.py`, `test_perfis.py`, `docs/ocr-dataset.md`
- PR: #47 (mergeado em 01/12, `Closes #13`)

### 2026-12-01 · S1-11 · Teste rápido do OCR: Donut com LoRA e rodadas de treino registradas
- Fase(s) DevOps: Code, Test, Build, Monitor
- O que fizemos: código de treino (carregamento do CORD v2, LoRA, laço próprio em `fp16`), avaliador de JSON válido com modo estrito e tolerante, comando de reavaliação e notebook do Colab. Três rodadas na T4 (50, 200 e 300 notas), cada uma registrada em `docs/ocr-experimentos.md` com o que mudou. A R3 (300 notas, 20 épocas, 59,8 min) atingiu o critério: JSON válido 95%, itens lidos 61%.
- Por quê assim: o teste é um gate barato do caminho crítico, e o critério foi combinado antes (90% e 50%), porque só JSON válido passaria mesmo sem ler nada. Rodamos o treino completo em CPU antes do Colab para pegar erros de código sem gastar sessão de GPU, e isso achou três problemas reais (vocabulário amarrado, conflito do PEFT com o Swin, mudança do `transformers` 5). Cada rodada mudou poucas coisas e foi registrada, para poder atribuir a melhora a uma causa.
- Como o mercado costuma fazer: rastreamento de experimentos (MLflow, Weights & Biases) com hiperparâmetros, métricas e commit por execução, e checkpoints salvos fora da sessão. Nós usamos um registro em Markdown e salvamos o adaptador no Drive; a S2-02 formaliza o versionamento.
- Para estudar: LoRA e PEFT; `trainable_token_indices` e vocabulário amarrado (weight tying); gradient checkpointing; mixed precision (`fp16`, `GradScaler`); curva de aprendizado; data leakage; rastreamento de experimentos (MLflow, W&B); reprodutibilidade (sementes, versões).
- Arquivos: `src/ocr/treino/`, `src/ocr/notebooks/s1_11_teste_rapido_donut.ipynb`, `src/ocr/requirements-treino.txt`, `docs/ocr-treino.md`, `docs/ocr-experimentos.md`
- PR: #47 (mergeado em 01/12, junto da S2-01, `Closes #12`)

### 2026-12-01 · S2-02 · Versionamento do dataset e dos pesos do OCR
- Fase(s) DevOps: Release, Operate
- O que fizemos: módulo `artefatos` com quatro comandos (publicar e baixar dataset e pesos) no Hugging Face Hub privado, versão por tag (`v1`, `r3`). Publicamos e baixamos de verdade, em pasta limpa, com a verificação de hash do dataset.
- Por quê assim: artefato grande não vai no Git, e "baixar com um comando" precisa funcionar no Colab, no Kaggle e na API. O código confere que o repositório é privado (a API cria público por padrão e ignora o pedido se o repositório existe), recusa republicar uma versão e só publica dataset íntegro. O token entra só por ambiente. A verificação real achou o que os testes com Hub simulado não acharam: variável `HF_TOKEN` antiga sobrepondo o login, token fine-grained sem permissão de escrita e o limite de 1.000 requisições por 5 minutos (429) em 2.510 arquivos, tratado com espera e nova tentativa.
- Como o mercado costuma fazer: registro de modelos e de dados com versão imutável (MLflow Model Registry, DVC, Hugging Face Hub), tokens de menor privilégio por ambiente e artefatos empacotados em poucos arquivos grandes, não milhares de pequenos.
- Para estudar: princípio do menor privilégio (token de leitura no Colab e de escrita no computador); imutabilidade de versões; rate limiting e backoff; precedência entre variável de ambiente e credencial salva.
- Arquivos: `src/ocr/artefatos/`, `src/ocr/tests/test_artefatos.py`, `docs/ocr-artefatos.md`, `.env.example`
- PR: #48 (mergeado em 01/12, `Closes #14`)

### 2026-12-01 · S1-04 · Contrato OpenAPI, esquema do banco e API em modo mock
- Fase(s) DevOps: Plan, Code, Test, Build
- O que fizemos: modelos Pydantic com exemplos (21), rotas de despensa, notas, OCR e chat, `openapi.json` exportado e testado contra desvio, modo `MOCK=1` que devolve os exemplos (sem ele, 501), formato único de erro. Esquema do Postgres em SQL numerado, aplicado por `python -m app.migracoes`, com índices únicos parciais para nota repetida. A CI ganhou um Postgres como serviço.
- Por quê assim: contrato primeiro para app e agentes trabalharem em paralelo; o mock é a própria API, então não há segundo código para manter. SQL numerado e psycopg puro entregam mais rápido que Alembic e ORM e são fáceis de explicar. O teste de desvio do `openapi.json` impede alterar o contrato sem perceber. Alterar o `compose.yaml` bateu num falso positivo do Vault Radar (hook global de push), então o mock entrou num `compose.mock.yaml` separado, em vez de contornar o bloqueio.
- Como o mercado costuma fazer: API-first com contrato versionado e testes de contrato (Pact, Schemathesis); migrações com Alembic ou Flyway e verificação no CI; servidores de mock gerados a partir do OpenAPI (Prism).
- Para estudar: contract testing; migrações e idempotência; índices únicos parciais; service containers no GitHub Actions; falsos positivos de varredura de segredos.
- Arquivos: `src/api/app/`, `src/api/migrations/001_despensa_e_notas.sql`, `src/api/openapi.json`, `src/api/tests/`, `compose.mock.yaml`, `docs/api-contrato.md`, `docs/api-esquema.md`, `docs/banco-de-dados.md`
- PR: #50 (mergeado em 01/12, `Closes #5`)

### 2026-12-01 · S1-03 · LLM por API e rastreio no LangFuse
- Fase(s) DevOps: Code, Test, Monitor
- O que fizemos: módulo `agentes` com configuração por variáveis de ambiente (`pydantic-settings`, chaves como `SecretStr`), cliente `ChatOpenAI` com `base_url` configurável (DeepSeek) e `CallbackHandler` do LangFuse; 8 testes com LLM simulado, job `agentes` na CI e um teste real manual com traço visível no LangFuse.
- Por quê assim: `base_url` configurável deixa trocar de provedor sem mudar código. A CI nunca chama o LLM real (custo, lentidão e segredo). O rastreio liga desde já, porque custo e latência por conversa entram na avaliação final (S3-12). A chave é do Yan e fica só no `.env`.
- Como o mercado costuma fazer: gateway de LLM (LiteLLM, OpenRouter), observabilidade com LangFuse ou LangSmith, segredos em cofre e rodízio de chave.
- Para estudar: observabilidade de LLM (traços, custo, latência); `SecretStr`; injeção de dependência para simular o LLM nos testes.
- Arquivos: `src/agents/agentes/`, `src/agents/tests/`, `.github/workflows/ci.yml`, `.env.example`, `docs/agentes-llm.md`
- PR: #49 (mergeado em 01/12, `Closes #4`)

### 2026-12-01 · S2-03 · Curva de aprendizado do OCR no Kaggle (em andamento)
- Fase(s) DevOps: Build, Test, Monitor, Operate
- O que fizemos: notebook do Kaggle que clona o repositório, baixa o dataset do Hugging Face (com espera e nova tentativa no limite de 429) e roda `executar_rodada`, que grava adaptador, textos gerados e um `run.json` com versão do dataset, commit do código, configuração, tempos, memória e métricas. Três rodadas com o mesmo número de passos: 500 notas (49% de itens lidos), 1.000 (54%) e 2.000 (56%). Análise de erros por tamanho de nota, degradação, layout e posição, com registro em `docs/ocr-experimentos.md`. Em 02/12, a R7 (entrada 1792×1344, parametrizada em `treino/entrada.py` e gravada em `entrada.json` ao lado do adaptador) subiu os itens lidos de 56% para 72% e os de notas com 16+ itens de 14% para 35%, ao custo de +40% de tempo e +1 GB de RAM na inferência; isso leva a EC2 de 8 GB (D11).
- Por quê assim: GPU gratuita (T4) com treino manual, e cada rodada deixa um registro reprodutível, para comparar por uma causa de cada vez. A curva fixou o número de passos para isolar o efeito da quantidade de dados. A análise por grupo derrubou uma hipótese (faltavam notas longas) e apontou outra (o texto fica pequeno na foto), o que muda o próximo treino: resolução, não mais dados.
- Como o mercado costuma fazer: orquestrar o treino em jobs reprodutíveis (SageMaker, Vertex, Kubeflow) com rastreio de experimentos (MLflow, W&B) e avaliação por fatias de dados (slice-based evaluation).
- Para estudar: curva de aprendizado e retorno decrescente; avaliação por fatias; resolução de entrada em modelos de visão; segredos no Kaggle (Secrets por notebook); margem de erro com amostras de 250.
- Arquivos: `src/ocr/treino/rodada.py`, `src/ocr/notebooks/s2_03_curva_de_aprendizado_kaggle.ipynb`, `docs/ocr-experimentos.md`
- PR: pendente em 04/12. Os 5 commits (R6, R7, S2-04, S2-05) estão em `feature/ocr` sem PR; fecha a #15 quando `r6` e `r7` estiverem no HF

### 2026-12-01 · S2-06 · OCR real na API
- Fase(s) DevOps: Code, Test, Deploy (parcial)
- O que fizemos: módulo `inferencia` (base mais adaptador LoRA mesclado, leitura de bytes de imagem para nota validada), serviço de OCR com carga na subida da API, `POST /ocr` real com tempo no cabeçalho e erros claros (415, 422), pesos baixados do Hugging Face por revisão fixada (`OCR_REVISAO`). Verificado de ponta a ponta com a r3: 1,2 a 2,4 s por nota no Mac, 2,9 GB de memória.
- Por quê assim: carregar o modelo uma vez evita pagar segundos de carga por requisição; a revisão fixada garante que a API sirva uma versão conhecida. O custo de memória aparece cedo e pressiona o tamanho da EC2 (D11).
- Como o mercado costuma fazer: servidores de modelo dedicados (Triton, TorchServe, BentoML), modelo em contêiner separado e autoescala; aqui, um processo único por restrição de custo.
- Para estudar: servir modelos (carga única, concorrência com lock); latência CPU contra GPU; `merge_and_unload` do LoRA; dimensionamento de memória.
- Arquivos: `src/ocr/inferencia/`, `src/api/app/servicos/ocr.py`, `ocr_donut.py`, `src/api/app/routers/ocr.py`, `docs/ocr-inferencia.md`
- PR: #51 (mergeado em 02/12, `Closes #18`)

### 2026-12-01 · S2-07 · Serviços de despensa e de ingestão de notas
- Fase(s) DevOps: Code, Test
- O que fizemos: serviço `servicos/despensa.py` (listar, vencimentos, adicionar, atualizar parcial, remover) com SQL puro e uma conexão por requisição que confirma ao sair e desfaz em erro; rotas `/despensa` ligadas a ele, mantendo o modo mock; 12 testes contra um Postgres real (serviço e rotas). A segunda etapa (02/12) acrescentou o serviço de ingestão: a nota lida pelo OCR vira rascunho, a confirmação grava na despensa e as correções do usuário ficam registradas (insumo da DAG 4). Nota repetida é detectada por três sinais (chave de acesso com até 4 dígitos diferentes, hash da imagem, data mais impressão dos itens) com índices únicos parciais; a tolerância de 4 dígitos foi medida contra os erros reais do OCR (R6 recupera 58% das chaves erradas; R7, 69%). 95 testes com Postgres.
- Por quê assim: a camada de serviço é o que torna verdadeiro "app e agentes usam os mesmos serviços". Testamos contra Postgres de verdade (esquema isolado por teste) porque o comportamento importante está no SQL. Validade fica vazia por padrão: a nota não traz vencimento e uma tabela de padrões seria chute.
- Como o mercado costuma fazer: repositório ou camada de serviço com injeção de dependência da conexão, testes de integração com Testcontainers e transação por requisição.
- Para estudar: injeção de dependência no FastAPI (`Depends`, `dependency_overrides`); transações no psycopg 3; atualização parcial (PATCH) com `exclude_unset`; testes com banco real.
- Arquivos: `src/api/app/servicos/despensa.py`, `src/api/app/database.py`, `src/api/app/routers/despensa.py`, `src/api/tests/test_servico_despensa.py`, `test_despensa_api.py`
- PR: #52 (mergeado em 02/12, `Closes #19`)

### 2026-12-02 · S2-14 · Supervisor e especialistas em LangGraph
- Fase(s) DevOps: Code, Test
- O que fizemos: três agentes em LangGraph (Inventário com 5 tools da despensa, Receitas com busca híbrida, cruzamento com a despensa e modo de preparo, e o supervisor que monta um plano ordenado com saída estruturada). Tools importam os serviços da API e a busca do RAG em processo. Prompts versionados em arquivos. 60 testes sem LLM (modelo falso com respostas combinadas, Postgres do CI) e execução manual com DeepSeek. O job `agentes` da CI ganhou um Postgres de serviço. Antes do PR, o subagente `revisor` achou falhas reais (um erro de banco ou de LLM derrubava o turno, nome em branco quebrava o banco, testes que não exercitavam a conexão de produção); foram corrigidas, e duas regras mal posicionadas (somar ao item existente no prompt, cruzamento dentro da tool) ficaram registradas como decisão e limitação.
- Por quê assim: tools em processo evitam rede interna e regra de negócio duplicada. O modelo falso torna o laço dos agentes determinístico e grátis na CI; a execução real é a única que acha falhas de prompt (avisos não pedidos, passos inventados, cruzamento unidirecional). O plano ordenado custa uma chamada de roteamento por turno e cobre os pedidos mistos. Ajustar o prompt olhando o próprio conjunto de avaliação invalida o resultado como medida de generalização, então registramos o acerto da primeira versão (90%) e deixamos o 31/31 como dado de desenvolvimento.
- Como o mercado costuma fazer: orquestração com LangGraph ou similares, avaliação offline de roteamento com conjunto separado (holdout), prompts como artefatos versionados (prompt registry), rastreio com LangFuse e testes de agentes com LLM simulado mais um conjunto de regressão com LLM real executado sob demanda.
- Para estudar: ReAct e laço de tool calling; saída estruturada; checkpointer e `thread_id`; injeção de dependência para testar agentes; holdout em avaliação de LLM; evals de roteamento.
- Arquivos: `src/agents/agentes/` (`supervisor.py`, `inventario.py`, `receitas.py`, `ferramentas/`, `prompts/`), `src/agents/tests/`, `.github/workflows/ci.yml`, `docs/agentes.md`
- PR: #54 (mergeado em 02/12, `Closes #26`)

### 2026-12-02 · S2-15 · LangFuse nos agentes (em andamento)
- Fase(s) DevOps: Code, Test, Monitor
- O que fizemos: o turno da conversa passa o `CallbackHandler` do LangFuse ao grafo, com sessão por conversa, tag `teste` ou `demo` e as versões dos prompts nos metadados. Dois testes sem rede (um gravador de callbacks confere os metadados) e uma verificação real com o DeepSeek, lendo o resultado de volta pela API de observações e de métricas do LangFuse.
- Por quê assim: o callback registra tudo sem instrumentar cada função, e a sessão agrupa os turnos para somar custo e tempo por conversa. A tag padrão `teste` evita misturar demonstração com avaliação. A verificação lendo a API (e não só olhando o painel) deixa o critério de aceite reproduzível. O custo ficou zero porque o modelo novo não está na tabela de preços do LangFuse: precisa cadastrar o preço.
- Como o mercado costuma fazer: observabilidade de LLM com traços, sessões, tags e custo por modelo (LangFuse, LangSmith, Helicone), com avaliação ligada aos traços.
- Para estudar: traço, observação e sessão; OpenTelemetry por trás do SDK 5; custo por tokens (entrada, saída, cache); por que a API antiga de traços foi desligada.
- Arquivos: `src/agents/agentes/supervisor.py`, `src/agents/tests/test_supervisor.py`, `docs/agentes.md`
- PR: pendente em 04/12 (commit 7a66b5e em `feature/agentes`, `Closes #27`). Junto veio o chat de terminal `python -m agentes.conversa` (b3c05ed, 03/12), que mostra rota, tools e o link do traço para aprender e ensaiar a demo

### 2026-12-01 · S2-04 · Validador do conjunto real de teste do OCR (em andamento)
- Fase(s) DevOps: Plan, Code, Test
- O que fizemos: o pacote `conjunto_real` define o formato das notas reais (um JSON ao lado de cada foto, com quem anotou, quem conferiu e a confirmação de que os dados pessoais estão borrados) e o comando `python -m conjunto_real validar`, que confere as duplas foto e JSON, rejeita foto com GPS no EXIF, pasta dentro do Git e chaves repetidas. 19 testes. As notas ficam fora do repositório, em `NOTAS_REAIS_DIR`.
- Por quê assim: as notas reais são dado pessoal e só servem de teste; a regra "nunca no Git, na conversa, no Hugging Face nem no treino" fica verificável por código, e não só por disciplina. O código nunca lê o conteúdo para a conversa: o relatório traz só contagens.
- Como o mercado costuma fazer: validação de esquema e de qualidade de dados antes de usar um conjunto (Great Expectations, Pydantic), detecção de dado pessoal (DLP) e remoção de metadados EXIF, rotulagem por duas pessoas com medida de concordância.
- Para estudar: LGPD e minimização de dados; EXIF e vazamento de localização; concordância entre anotadores (Cohen kappa); conjunto de teste separado do treino.
- Arquivos: `src/ocr/conjunto_real/`, `src/ocr/tests/test_conjunto_real.py`, `docs/ocr-notas-reais.md`
- PR: pendente (commit 018b8d9 em `feature/ocr`). A issue #16 só fecha com as ~20 notas anotadas

### 2026-12-02 · S2-05 · Medição do OCR por conjunto (em andamento)
- Fase(s) DevOps: Test, Monitor
- O que fizemos: o comando `python -m medicao` mede o adaptador em conjuntos sintético e real, separados: itens lidos (descrição exata e tolerante), quantidade, unidade, data, chave de acesso e a fração de notas 100% corretas, por tamanho de nota, perfil de degradação e layout; no conjunto real só saem números agregados. A R7 no teste sintético (250 notas): itens lidos 81% (72% na validação), nota 100% correta 57%.
- Por quê assim: medir sintético e real separados evita esconder a diferença de domínio; o "nota 100% correta" é a métrica que o usuário sente, porque um item errado obriga a corrigir a nota. A faixa 72 a 81% fica documentada porque o conjunto de teste tem 250 notas (margem de erro grande).
- Como o mercado costuma fazer: avaliação por fatias de dados (slice-based), conjunto "dourado" com versão, intervalos de confiança e relatórios de modelo (model cards).
- Para estudar: intervalo de confiança para proporções; métricas de extração de informação (acerto por campo contra exato); viés entre dado sintético e real; model cards.
- Arquivos: `src/ocr/medicao/`, `src/ocr/tests/test_medicao.py`, `docs/ocr-avaliacao.md`
- PR: pendente (commit a6d9d59 em `feature/ocr`). A tabela real, as falhas mais comuns e o registro no Docs dependem da S2-04

### 2026-12-02 · S1-09 · Conjuntos de avaliação do RAG e dos agentes
- Fase(s) DevOps: Plan, Test
- O que fizemos: 30 consultas do RAG em português e inglês, cada uma com as receitas relevantes marcadas (458 no total, de 891 candidatos juntados dos três métodos de busca), e 31 conversas dos agentes com a rota e as tools esperadas, mais 12 itens de despensa-base. Testes de formato rodam na CI. Uma folha de 10 consultas fica para outra pessoa conferir.
- Por quê assim: sem conjunto de avaliação, "melhorou" é opinião. A relevância foi julgada por pooling (juntar os melhores de vários métodos e julgar o conjunto) com critério escrito, para não favorecer o método que será medido. Limitação assumida: um julgador só, que é a IA; a conferência humana de uma amostra mitiga.
- Como o mercado costuma fazer: coleções de teste com pooling e julgamento humano (TREC), concordância entre julgadores, e, mais recente, LLM como juiz calibrado com amostra humana.
- Para estudar: pooling e viés de agrupamento; Recall@k, Precision@k e MRR; LLM-as-judge e sua calibração; ajuste de prompt no mesmo conjunto de avaliação (vazamento).
- Arquivos: `src/rag/avaliacao/`, `src/agents/avaliacao/conversas.json`, `src/rag/tests/test_conjunto_de_avaliacao.py`, `src/agents/tests/test_conjunto_de_avaliacao.py`, `docs/avaliacao-conjuntos.md`
- PR: #53 (mergeado em 02/12, `Closes #10`)

### 2026-12-04 · Replanejamento · Prazo, cortes e troca de nuvem
- Fase(s) DevOps: Plan
- O que fizemos: sincronização completa do repositório (todas as branches, PRs, issues e CI) e replanejamento com capacidade medida em blocos. O gate de 03/12 falhou no app e nos dados; o prazo real passou a ser a produção em 07/12, com congelamento proposto em 06/12 à noite. Cortes aceitos: CD manual e leitura de nota mínima. O deploy saiu da AWS para a Azure (créditos de estudante). Conferimos pela API do Hugging Face que os pesos `r3` a `r7` e o dataset `v1` estão publicados.
- Por quê assim: o plano só vale se a conta de capacidade fecha; cortar com estimativa explícita (quanto economiza, o que se perde) deixa a decisão com o grupo e registrada. Trocar de nuvem por crédito disponível é uma decisão de custo legítima, mas muda issues já escritas (registry, nome dos serviços) e precisa constar no Docs.
- Como o mercado costuma fazer: planejamento por capacidade (velocity) e corte de escopo negociado; gates de integração com data; escolha de nuvem por custo e crédito, com infraestrutura como código para trocar de provedor com menos atrito (Terraform).
- Para estudar: gerenciamento de escopo e MVP; *timeboxing*; equivalências AWS e Azure (EC2 e Virtual Machines, ECR e Azure Container Registry, Budgets e Cost Management); desalocar VM na Azure contra apenas parar.
- Arquivos: `.claude/estado/pipeline.md` (Realidade do prazo, Foco por dia, D11, D22, D23, Cortes)
- PR: não se aplica (planejamento)

### 2026-12-05 · Autenticação própria · Contas e dados isolados
- Fase(s) DevOps: Plan, Code, Test
- O que fizemos: adicionamos cadastro/login na API com hash Argon2id e JWT HS256 de uma hora; cada conta tem despensa, notas e perfil isolados. A migração 003 atribui os dados legados a uma conta inicial inativa, que é ativada por comando. O app salva o token no Expo SecureStore e protege as rotas privadas.
- Por quê assim: o grupo escolheu não depender do Cognito, evitando serviço gerenciado e mantendo custo zero no MVP. A chave JWT fica em variável de ambiente; HTTPS é obrigatório antes de expor a API.
- Como o mercado costuma fazer: aplicações usam provedores OIDC gerenciados ou um serviço próprio com armazenamento seguro de senhas, sessões curtas e isolamento validado no servidor. Neste MVP não há recuperação de senha, limitação de tentativas nem renovação do token.
- Para estudar: Argon2id e armazenamento de senha; JWT Bearer e expiração; autorização por proprietário; migrações de dados legados; TLS/HTTPS.
- Arquivos: `src/api/app/seguranca.py`, `src/api/app/routers/auth.py`, `src/api/app/servicos/contas.py`, `src/api/migrations/003_contas_e_dados_por_usuario.sql`, `src/app/src/auth/`, `docs/api-contrato.md`, `docs/api-esquema.md`
- PR: nenhum; alterações locais em `feat/app`. API: 106 passaram e 2 falharam em testes preexistentes de validade; 14 testes focados passaram. App: lint e `npx tsc --noEmit` passaram.
- PR: #43 (mergeado em 30/11; fechou a issue #11)