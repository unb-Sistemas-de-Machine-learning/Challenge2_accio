# Pipeline do projeto (plano vivo)

Mantido pelo Claude. A verdade é o repositório: ao começar cada sessão, sincronize este arquivo com issues, PRs e CI.
Última sincronização: 04/12/2026, 14h (`/replanejar`: prazo real é produção em 07/12; deploy na Azure; cortes aceitos: CD manual e S3-01 mínima. Remoto igual ao das 13h; HF conferido: tags `r3` a `r7` e dataset `v1` publicados).

Status usados: `[feito]` `[andamento]` `[pendente]` `[bloqueado]` `[corte?]` (candidato a corte, decisão do grupo).

## Agora

- **Autenticação própria** implementada localmente em `feat/app`: migração 003, Argon2id/JWT de 1 h, isolamento por conta e sessão Expo SecureStore.
- Verificação: 106 testes da API passaram e 2 falharam em testes preexistentes de validade; 14 testes focados em autenticação/inicialização passaram; lint e TypeScript do app passaram.
- Ainda sem commit/PR. Antes do teste manual: configurar `JWT_SECRET_KEY` no `.env`, aplicar migrações e executar `python -m app.preparar_conta_inicial` para preservar os dados antigos.
- Não expor a API por HTTP; HTTPS é obrigatório em acesso público. A decisão de autenticação também precisa ser copiada para o Docs do grupo.
- Próximo: validar cadastro/login pelo app contra a API local; manter os dois testes de validade como pendência separada.
- **Replanejado em 04/12:** aplicação em produção até **07/12** (decisão do Ângelo); congelamento proposto em **06/12 à noite** (tag `v1.0.0`); deploy na **Azure** (créditos de estudante). Cortes aceitos: **CD manual** (S3-10) e **S3-01 mínima**. Folga estimada: ~1 bloco.
- **Hoje (04/12):** abrir os PRs de `feature/agentes` (`Closes #27`) e `feature/ocr` (`Closes #15`, HF já confere), depois S3-02 (endpoint de chat e perfis) e S3-01 mínima.
- **Gate de 05/12 à noite:** app do Matheus e DAGs 1 e 2 do Yan na `develop` (os dois trabalham localmente). Se não, plano B da demo e decisão de cortes.
- **Pendências do Ângelo:** cadastrar o preço do `deepseek-flash` no LangFuse; trazer as notas reais (até 06/12); criar a conta ou assinatura Azure for Students e conferir a cota de vCPU; decidir D20; apagar `src/ocr/notas_reais/`; avisar app e agentes que nota repetida responde `200`; colar decisões e `docs/*.md` no Docs (incluindo os cortes como limitação); convidar colegas no LangFuse; D12.

## Fluxo de branches (decisão do Ângelo, 29/11)
`main` (validada) ← `develop` (integração) ← `chore/geral` (DevOps), `feature/ocr`, `feature/agentes`, `feature/airflow`, `feature/rag`, `feature/api`, `feature/app`. Colegas só dão suporte; o avanço é Ângelo + Claude, uma etapa de cada vez com o porquê.

## Realidade do prazo

**Replanejado em 04/12 (14h).** O prazo real é a aplicação **em produção em 07/12**, dia da demo (o `CLAUDE.md` ainda fala em congelar em 05/12). Proposta adotada no plano: código até **06/12 à noite** (tag `v1.0.0` e deploy final), e 07/12 de manhã só para conferir a produção, fechar o Docs e ensaiar. Capacidade: resto de 04/12 ~3,5 blocos, 05/12 ~4,5, 06/12 ~4,5, 07/12 de manhã ~2,5 (1 bloco = meia sessão). Demanda do Ângelo depois dos cortes aceitos: ~13,5 blocos contra ~15. **Folga: ~1 bloco.** Colegas fora da conta: Matheus faz o app e Yan as DAGs, nas máquinas deles; o que subirem até o gate de 05/12 à noite entra na integração.

Demanda (estimativa em blocos): PRs parados 0,25; S3-02 1,5; S3-01 mínima 1; S2-13 1,5; S3-08 1,5; S3-10 (CD manual) e S3-11 (VM Azure) 1,25; S3-04 1; S3-09 0,5; S2-04 e S2-05 reais 1,5; S3-12 1; S3-13 1,5; S3-14 1.

**Caminho crítico** (o que, se atrasar, atrasa a produção):
- Agentes e API: S3-02 e S3-01 (04/12) → S3-08 imagem Docker (05/12) → S3-04 integração (06/12) → S3-10 deploy manual na VM Azure (06/12) → tag `v1.0.0` (06/12 à noite) → produção conferida e demo (07/12).
- App (Matheus): S1-05 → S2-08 → S3-03 → gate de 05/12 à noite → S3-04.
- Dados (Yan): S2-09, S2-10 e S2-11 → S2-12 (DAGs 1 e 2, em "Nunca cortar") → gate de 05/12 à noite.
- Em paralelo, sem bloquear o deploy: S2-13 (re-rank e medição, em "Nunca cortar") em 05/12; S2-04 e S2-05 reais e S3-12 em 06/12.

**Riscos:** o app e as DAGs dependem de colegas sem prazo combinado no repositório; a imagem com torch e os pesos da R7 é pesada para construir numa VM de 2 vCPU; a cota de vCPU da assinatura de estudante pode limitar o tamanho da VM; deploy perto da demo (mitigação: primeiro deploy em 05/12, mesmo incompleto).

Histórico do prazo: em 01/12 o plano tinha folga zero com congelamento em 05/12 e 2 sessões por dia; o gate de 03/12 falhou no app e nos dados.

## Etapas

Colunas: código (número no GitHub) | o quê | quem | depende de | alvo | status | evidência (branch, PR, data).

### Etapa 0. Fundação (27 a 29/11)
| Issue | O quê | Quem | Depende de | Alvo | Status | Evidência |
|---|---|---|---|---|---|---|
| S1-01 (#2) | Repo e GitHub Project | Ângelo | nada | 22/11 | [feito] | estrutura na main |
| S1-02 (#3) | Compose: Postgres pgvector + FastAPI `/health` | Ângelo | S1-01 | 28/11 | [feito] | PR #42, 29/11 (1 dia de atraso); CI verde na develop |
| CI v0 (sem issue; vai no PR do S1-02, citar S3-10) | Workflow de PR: ruff, pytest, varredura de segredos | Ângelo | S1-02 | 28/11 | [feito] | PR #42, 29/11; falta exigir os checks no ruleset |
| S1-03 (#4) | LLM por API + LangFuse Cloud | Ângelo (chave DeepSeek do Yan) | S1-01 | 28/11 | [feito] | PR #49, 01/12 (3 dias de atraso). Teste real: DeepSeek respondeu e o traço apareceu no LangFuse (região US). Falta convidar o grupo no projeto |
| S1-04 (#5) | Contrato OpenAPI + esquema do banco | Ângelo (Rodrigo sem tempo, 01/12) | S1-01 | 29/11 | [feito] | PR mesclado em 01/12 (2 dias de atraso): esquema + migrações, contrato OpenAPI com mock. Revisão do app e dos agentes pendente de resposta |

### Etapa 1. OCR, caminho crítico (28/11 a 01/12)
| Issue | O quê | Quem | Depende de | Alvo | Status | Evidência |
|---|---|---|---|---|---|---|
| S1-10 (#11) | Esquema JSON da nota + gerador sintético | Ângelo, Matheus | S1-03 | 29/11 | [feito] | PR #43, 30/11 (1 dia de atraso); CI verde. Critério "LLM gera as notas" atendido por D3: o LLM gerou o catálogo uma vez. Falta o grupo aprovar o esquema na issue |
| S1-11 (#12) | Gate: Donut + LoRA aprende o formato com 50 notas? | Ângelo, Matheus | S1-10 | 29/11 | [feito] | PR #47, 01/12 (2 dias de atraso); issue fechada. R3 (commit 15a315a): JSON 95%, itens lidos 61%, seguir com o Donut. Rodou com 300 notas e 20 épocas (desvio registrado). Falta colar a decisão no Docs |
| S2-01 (#13) | Dataset v1 (2 a 3 mil) + divisão treino/val/teste | Ângelo, Matheus | S1-10 | 30/11 | [feito] | PR #47, 01/12 (1 dia de atraso); issue fechada. v1 em `data/ocr/v1` (2000/250/250, 533 MB, gerador c4096db), sem vazamento. Falta colar `docs/ocr-dataset.md` no Docs |
| S2-02 (#14) | Versionar dataset e pesos fora do Git | Ângelo, Matheus | S2-01 | 30/11 | [feito] | PR #48, 01/12 (1 dia de atraso). Dataset `v1` e pesos `r3` no HF privado (`ang3lol`), download verificado; limite de 1.000 requisições por 5 min tratado com nova tentativa |
| S2-03 (#15) | Primeiro fine-tuning + curva (500/1.000/2.000) | Ângelo, Matheus | S1-11, S2-01 | 04/12 (PR) | [andamento] | Curva R4 49%, R5 54%, R6 56%; **R7 (1792×1344, 02/12): itens lidos 72%**, JSON válido 98% (estrito 85%), data 92%, chave 70%; 16+ itens: 14% → 35%. 185,9 min na T4. Custo no deploy: +40% de tempo e 4,2 GB de RAM (R6: 3,2). Detalhes em `docs/ocr-experimentos.md`. **04/12:** código e docs da R6 e R7 estão em `feature/ocr` (commits de 01 e 02/12), **sem PR para a `develop`**; pesos `r6` e `r7` só em `weights/ocr` (HF não confirmado). Os critérios da issue (notebook, pesos fora do Git, curva) estão atendidos: fecha com o PR (`Closes #15`) depois de publicar `r6` e `r7`. Falta a decisão do grupo (R7 final, EC2 de 8 GB) |
| S2-04 (#16) | ~20 notas reais borradas e anotadas (só teste) | Matheus, Ângelo | S1-10 | 06/12 | [andamento] | Ferramenta pronta em `feature/ocr` (018b8d9, 01/12): formato (JSON ao lado da foto, com `anotado_por`, `conferido_por` e `dados_pessoais_borrados`), `python -m conjunto_real validar` com `NOTAS_REAIS_DIR`, 19 testes, `docs/ocr-notas-reais.md`. **04/12:** sem notas reais ainda; a issue só fecha com ~20 notas anotadas e conferidas por uma segunda pessoa. Pacote não pode se chamar `notas_reais` (regra do `.gitignore`); apagar a pasta antiga `src/ocr/notas_reais/` |

### Etapa 2. Dados e RAG (Yan; 28/11 a 02/12)
| Issue | O quê | Quem | Depende de | Alvo | Status | Evidência |
|---|---|---|---|---|---|---|
| S1-07 (#8) | Airflow no Compose (perfil) | Yan (Ângelo no ambiente) | S1-02 | 29/11 | [feito] | PR #46, 01/12 (2 dias de atraso) |
| S1-06 (#7) | Explorar RecipeNLG Lite e carregar no Postgres | Yan | S1-04, S1-02 | 29/11 | [feito] | PR #44, 01/12 (2 dias de atraso) |
| S1-08 (#9) | Embeddings, índices e busca híbrida com RRF | Yan | S1-06 | 30/11 | [feito] | PR #45, 01/12 (1 dia de atraso) |
| S2-09 (#21) | Padronizar ingredientes + DAG `ingestao_receitas` | Yan | S1-06, S1-07 | gate 05/12 à noite | [pendente] | Yan trabalhando nas DAGs localmente (04/12). Nada no repositório; só existe a DAG de exemplo |
| S2-10 (#22) | Nutrição com TBCA | Yan | S1-06 | gate 05/12 à noite | [pendente] | Alvo é hoje. Nada no repositório (nenhum código de TBCA). Sem ela, os filtros de calorias não funcionam; plano B de menor custo: estimativa do LLM marcada como estimativa (D13) |
| S2-11 (#23) | Culinária, categoria e tempo de preparo | Yan | S1-06 | gate 05/12 à noite | [pendente] | Alvo é hoje. Nada no repositório. Sem ela, os filtros de culinária, categoria e tempo não filtram nada (colunas vazias) |
| S2-12 (#24) | DAG `enriquecimento_receitas` | Yan | S1-08, S2-09, S2-10, S2-11 | gate 05/12 à noite | [pendente] | Depende de S2-09, S2-10 e S2-11, que não começaram |

### Etapa 3. Serviços e app (29/11 a 02/12)
| Issue | O quê | Quem | Depende de | Alvo | Status | Evidência |
|---|---|---|---|---|---|---|
| S1-05 (#6) | Esqueleto do app com Expo | Matheus (por ora, 01/12) | S1-01 | gate 05/12 à noite | [pendente] | Matheus trabalhando localmente (04/12: resolveu o problema do Expo; o app ainda não alcança a API pelo Expo, provavelmente por usar `localhost` em vez do IP do computador na rede). Nada no repositório; não existe `feature/app` |
| S2-06 (#18) | OCR na API (mock primeiro, pesos reais depois) | Matheus, Ângelo | S1-04, S2-03 | mock 30/11, real 02/12 | [feito] | PR #51, 01/12 (1 dia antes do alvo); issue fechada; CI verde na `develop`. Módulo `inferencia` + `POST /ocr` real (adaptador do HF). Verificado com o `r3`: 1,2 a 2,4 s por nota (CPU do Mac), 2,9 GB. Falta medir com os pesos finais (R7); imagem Docker com torch é da S3-08 |
| S2-07 (#19) | Serviços de despensa e ingestão | Ângelo (Rodrigo sem tempo) | S1-04, S1-02, S2-06 | 01/12 | [feito] | PR #52, 01/12 (no prazo); issue fechada; CI verde na `develop`. Despensa e ingestão reais (`servicos/despensa.py`, `servicos/ingestao.py`), chave aproximada com tolerância 4 (medida na R6), 95 testes com Postgres. Contrato: nota repetida responde `200`; app e agentes ainda não foram avisados |
| S2-08 (#20) | Telas Despensa, Enviar nota, Validação | Matheus (app, desde 04/12; antes Rodrigo) | S1-05, S2-07 | gate 05/12 à noite | [pendente] | Matheus, localmente; depende da S1-05. Nada no repositório em 04/12 |

### Etapa 4. Agentes (29/11 a 03/12)
| Issue | O quê | Quem | Depende de | Alvo | Status | Evidência |
|---|---|---|---|---|---|---|
| S1-09 (#10) | Conjuntos de avaliação do RAG (~30) e dos agentes (~30) | Pedro, Ângelo | S1-06 | 02/12 | [feito] | PR #53 mesclado em 02/12 (`feature/rag`): 30 consultas do RAG com 458 relevantes marcados (891 candidatos, julgados pela IA com critério escrito) e 31 conversas dos agentes com rotas e tools esperadas; testes de formato; `docs/avaliacao-conjuntos.md`. Falta só a conferência da folha de 10 consultas por outra pessoa (amostra)
| S2-13 (#25) | Avaliar RAG: vetorial, híbrido, híbrido + re-rank | Pedro, Ângelo | S1-08, S1-09 | 05/12 | [pendente] | Atrasada 1 dia (alvo 03/12). Conjuntos de avaliação prontos (S1-09, PR #53); falta o re-rank com cross-encoder e a medição (vetorial, híbrido, híbrido + re-rank) |
| S2-14 (#26) | Supervisor + Inventário + Receitas | Pedro, Ângelo | S1-03, S1-08, S2-07 (não espera mais a S2-13) | 03/12 (feito em 02/12) | [feito] | PR #54 mesclado em 02/12 (`feature/agentes` → `develop`), issue fechada, CI verde. Inventário (5 tools), Receitas (busca híbrida, cruzamento, modo de preparo), supervisor com plano ordenado e `MemorySaver`, prompts versionados. Roteamento: 28/31 (90%) na 1ª versão do prompt, 31/31 após ajuste no próprio conjunto (não mede generalização). `docs/agentes.md`. Limitações: filtros de tempo, categoria e calorias vazios até a S2-11 e a S2-10; regra de somar ao item existente mora no prompt (D20) |
| S2-15 (#27) | LangFuse nos agentes | Pedro, Ângelo | S1-03, S2-14 | 04/12 (PR) | [andamento] | Código pronto em `feature/agentes` (7a66b5e, 02/12): `conversar` com rastreador, sessão por conversa, tags `teste`/`demo` e versão dos prompts; verificado no LangFuse com o DeepSeek real (tools, tempo e tags). Chat de terminal `python -m agentes.conversa` (b3c05ed, 03/12). **Sem PR** (`Closes #27`). Falta cadastrar o preço do `deepseek-flash` no LangFuse (custo aparece 0) |
| S3-01 (#28) | Tool de nota + porteiro no Inventário | Pedro, Ângelo | S2-07, S2-14, S2-06 | 04/12 (mínima) | [pendente] | **Escopo mínimo (corte aceito em 04/12):** `ler_nota` reaproveita o serviço de ingestão existente; porteiro por lista fixa de categorias do catálogo; sem confirmação de itens ambíguos no chat. Base pronta: Inventário com tools e rastreio |
| S3-02 (#29) | Perfis prático/nutrição + endpoint de chat | Pedro, Ângelo | S2-14 (nutrição simulada até a S2-12) | 04/12 | [pendente] | Alvo é hoje. Base pronta: `conversar(...)` com memória, sessão, tags e marca `[imagem anexada]`; falta o endpoint `POST /chat`, perfis e a imagem da API conter `src/agents`, `src/rag` e o MiniLM |
| S3-03 (#30) | Telas Chat e Perfil | Matheus (app, desde 04/12; antes Rodrigo) | S2-08, S3-02 | gate 05/12 à noite | [pendente] |  |

### Etapa 5. Integração, entrega e operação (02 a 06/12)
| Issue | O quê | Quem | Depende de | Alvo | Status | Evidência |
|---|---|---|---|---|---|---|
| S2-05 (#17) | Medir OCR: sintético e real separados | Matheus, Ângelo | S2-03, S2-04 | 06/12 (real) | [andamento] | `python -m medicao` pronto (a6d9d59, `feature/ocr`, sem PR): itens, quantidade, unidade, data, chave, nota 100% correta; por tamanho, perfil e layout; real por enquadramento. R7 no teste sintético (250 notas): itens lidos 81% (validação 72%), nota 100% correta 57%, degradação forte 44%. `docs/ocr-avaliacao.md`. **Falta o conjunto real (S2-04)** para a tabela real, as falhas mais comuns e o registro no Docs |
| S3-05 (#32) | DAG `geracao_notas_sinteticas` (embrulha o gerador) | Yan | S2-01, S2-02 | sem data | [corte?] sem capacidade; gatilho na seção Cortes | |
| S3-08 (#35) | Dockerfiles + Compose de deploy | Ângelo | S2-06, S3-03 | 05/12 | [pendente] | 04/12: só existem Dockerfiles da `api` e do `airflow`; faltam agentes, OCR (torch) e o Compose de deploy (D10) |
| S3-09 (#36) | Testes automatizados (cada PR traz os seus; aqui o ponta a ponta) | Ângelo | S3-04 | 06/12 | [pendente] |  |
| S3-04 (#31) | Integração fim a fim sem mocks | Ângelo | S3-01, S3-03, S2-06 | 06/12 | [pendente] |  |
| S3-10 (#37) | CI/CD completo (build, ECR, deploy) | Ângelo | S3-08, S3-09 | 06/12 | [pendente] | **CD manual (corte aceito em 04/12):** workflow `workflow_dispatch` que entra na VM Azure, atualiza para a tag, sobe o Compose e roda o teste de fumaça no `/health`. Sem registry nem push automático. A CI já existe (jobs de lint, testes e segredos) |
| S3-11 (#38) | AWS: EC2 + alarme de custo + desligamento | Ângelo | S3-10 | 05/12 (VM) e 06/12 (deploy) | [pendente] | **Na Azure, não na AWS** (decisão do grupo, 04/12, créditos de estudante; a issue cita AWS). VM com 8 GB (D11), orçamento com alerta e desligamento automático agendado; desalocar quando não estiver em uso |
| S3-12 (#39) | Avaliação final dos agentes, custo e latência | Pedro, Ângelo | S3-04, S1-09, S2-15 | 06/12 | [pendente] |  |
| S3-06 (#33) | DAG `qualidade_ocr` | Yan | S2-07 | sem data | [corte?] sem capacidade; gatilho na seção Cortes | |
| S3-07 (#34) | Segundo treino do OCR | Matheus, Ângelo | S2-05, S3-05 | sem data | [corte?] sem capacidade; gatilho na seção Cortes | |
| S3-13 (#40) | Docs completo (métricas, riscos, limitações) | Ângelo | S2-05, S2-13, S3-07, S3-12 | 07/12 de manhã (rascunho contínuo) | [pendente] |  |
| S3-14 (#41) | Roteiro, ensaio, vídeo reserva, tag `v1.0.0` | Ângelo | S3-04, S3-11, S3-13 | 06/12 tag; 07/12 ensaio e demo | [pendente] |  |

## Esteira DevOps (evolui junto com o código)

A ideia é *shift-left*: a CI nasce no primeiro PR com código e cresce a cada etapa, em vez de ser montada só no fim (S3-10).

| Versão | O que a esteira faz | Gatilho | Entra junto com | Status |
|---|---|---|---|---|
| CI v0 | ruff (lint e formato), pytest, varredura de segredos; jobs `API`, `OCR`, `RAG`, `Airflow`, `Compose` e `Agentes` (com Postgres pgvector de serviço), e `Varredura de segredos` | pull_request e push na main e na develop | S1-02, S1-10, S1-06, S1-07, S2-14 | [feito] (verde na `develop` em 02/12; um erro de rede ao baixar a imagem do gitleaks no `ghcr.io` derrubou o job de segredos uma vez, e a execução seguinte passou) |
| CI v1 | Testes com Postgres pgvector como *service container* (API, RAG e agentes: feito); `docker compose config` (feito); build da imagem da API sem publicar (falta) | pull_request | S1-02 / S1-06 | [andamento] |
| CI v2 | Job do app (instalação, checagem de tipos, lint) só quando `src/app` muda | pull_request | S1-05 | [pendente] |
| CD v1 | Construção das imagens na própria VM Azure a partir da tag (sem registry, por causa do corte "CD manual" e do tamanho da imagem com torch) | manual | S3-08 / S3-10 | [pendente] |
| CD v2 | Deploy na VM Azure por `workflow_dispatch` (SSH, `git checkout` da tag, `docker compose up -d --build`) + teste de fumaça no `/health` | manual | S3-10, S3-11 | [pendente] |
| Release | Tag `v1.0.0`, release notes, código congelado | manual em 06/12 à noite | S3-14 | [pendente] |
| Operação | Orçamento com alerta na Azure, desligamento automático da VM, LangFuse, painel do Airflow (no Mac), logs | contínuo | S3-11, S2-15 | [andamento] (LangFuse ligado nos agentes) |

## Foco do Ângelo por dia (replanejado em 04/12)
- **04/12 (hoje; ~3,5):** PRs de `feature/agentes` e `feature/ocr` (0,25); S3-02 endpoint de chat e perfis (1,5); S3-01 mínima (1). Cadastrar o preço no LangFuse.
- **05/12 (~4,5):** S2-13 re-rank e medição (1,5); S3-08 imagem Docker e Compose de produção (1,5); S3-11 VM Azure com orçamento, desligamento automático e um primeiro deploy, mesmo incompleto (0,75). **Gate à noite:** app e DAGs 1 e 2 na `develop`.
- **06/12 (~4,5):** S3-04 integração com o app (1); S3-10 workflow de deploy manual e deploy (0,5); S3-09 teste de fumaça ponta a ponta (0,5); S2-04 e S2-05 com as notas reais (1,5); S3-12 avaliação final (1). **Congelamento e tag `v1.0.0` à noite.**
- **07/12 (manhã; ~2,5):** conferir a produção; S3-13 Docs final (1,5); S3-14 roteiro e ensaio (1); demo.
- **Gate de 05/12 à noite:** app conectando na API e DAGs 1 e 2 na `develop`? Se não, plano B da demo (app mínimo ou demonstração pela API e pelo chat) e decisão de cortes.

## Decisões pendentes e riscos técnicos (levar às perguntas na hora certa)

| # | Assunto | Quando decidir | Recomendação do Claude | Status |
|---|---|---|---|---|
| D1 | Crédito de API do LLM (ChatGPT Plus não inclui API) | S1-03 | Confirmar já; sem crédito, nada de gerador nem agentes | decidido: DeepSeek por API com a chave do Yan (S1-03); o custo no LangFuse depende de cadastrar o preço do `deepseek-flash`, e a tarifa tem pico e fora do pico (o dobro, 01h–04h e 06h–10h UTC em dias úteis) |
| D2 | O OCR devolve a descrição **como impressa** ("LEITE INT PARM 1L") ou já normalizada ("leite integral")? | S1-10 | Como impressa + campos estruturados; normalização fica no Inventário/API. O modelo aprende a ler, não a interpretar | decidido em 30/11 (Ângelo): como impressa; a normalização futura pode ser tabela de correspondência ou tarefa de DAG |
| D3 | Gerador: LLM por nota (caro, lento) ou LLM gera **uma vez** um catálogo de produtos com abreviações e o código sorteia as notas? | S1-10 | Catálogo uma vez + sorteio com semente: barato, reprodutível, total sempre bate | decidido e feito em 30/11: catálogo gerado na sessão (185 produtos-base, ~5,4 mil descrições), sem crédito de API (D1 segue aberto para os agentes) |
| D4 | Ponto de partida do Donut: `donut-base` ou o checkpoint já ajustado em cupons (CORD v2)? | S1-11 | Testar o de CORD v2 primeiro (já conhece cupom) | decidido e confirmado em 01/12: CORD v2 funcionou (R2 e R3) |
| D5 | Se o LoRA não aprender o formato em 50 notas: fine-tuning completo do decoder ou plano B (PaddleOCR + LLM)? | S1-11 | Tentar fine-tuning completo do decoder antes do plano B; cabe numa T4 com fp16 | desnecessário: o LoRA aprendeu o formato (R3) |
| D6 | Onde guardar dataset e pesos (S2-02) | S2-02 | Hugging Face Hub privado (grátis, baixa fácil no Colab, versiona por tag) | decidido em 01/12 (Ângelo): HF Hub privado, conta pessoal |
| D7 | **Idioma da busca**: receitas em inglês, usuário pergunta em português, re-rank MiniLM é só inglês | S1-08 | Agente de Receitas reescreve a consulta em inglês antes da tool; embeddings e tsvector em inglês | decidido e feito (S2-14, PR #54): o agente de Receitas reescreve o pedido em inglês e responde em português |
| D8 | **Vocabulário de ingredientes**: despensa em português (da nota) e receitas em inglês. Como `cruzar_com_despensa` casa os dois? | S1-04 / S2-10 | Usar o nome da TBCA (português) como chave canônica dos dois lados: ingrediente EN → TBCA no enriquecimento; item da nota → TBCA na ingestão | decidido provisoriamente e feito (S2-14): o modelo traduz os itens da despensa ao chamar `cruzar_com_despensa`; a chave TBCA só entra se a S2-10 existir |
| D9 | Agentes chamam os serviços por HTTP ou em processo (mesmo FastAPI)? | S2-14 | Em processo (camada de serviço compartilhada): sem rede interna, mesma regra de negócio | decidido e feito (S2-14): tools em processo importando `src/api` e `src/rag` |
| D10 | Uma imagem Docker (API + agentes + OCR) ou várias? | S3-08 | Uma imagem `api` com PyTorch CPU: cabe numa EC2 só e economiza memória | aberto |
| D11 | Tamanho da VM de produção (Azure desde 04/12) | S3-11 | VM com 8 GB e 2 vCPU (na Azure, por exemplo `Standard_B2ms`, ~US$ 0,08/h; conferir na calculadora). Medido no Mac: OCR R7 4,2 GB; com API, agentes, MiniLM, cross-encoder, Postgres e sistema, ~6 a 7 GB. 4 GB só caberia com a R6 e sem cross-encoder. Airflow fica no Mac. Tempo por nota em 2 vCPU ainda não medido | 8 GB proposto; provedor trocado para Azure em 04/12; tamanho a confirmar na S3-11, conforme a cota da assinatura de estudante |
| D12 | Proteção da `main` e `develop` | S1-02 | Feito em 29/11: ruleset `proteger-main` ativo (sem bypass; bloqueia delete e force push; exige PR). Falta exigir o check da CI quando ela existir | parcial |
| D13 | TBCA: licença e forma de obter | S2-10 | Plano B TACO se a TBCA não permitir uso ou download | aberto |
| D14 | Contas no MVP (autenticação própria) | S1-04 / S3-03 | Cadastro e login na API, Argon2id, JWT de 1 h e token no SecureStore; sem e-mail ou renovação nesta etapa | decidido e implementado localmente em 05/12/2026; teste manual e Docs do grupo pendentes |
| D15 | `Closes #n` só fecha issue em PR para a branch padrão | S1-02 | `develop` é a branch padrão desde 29/11 | decidido e feito |
| D16 | Nome da branch de integração | S1-02 | `develop` (criada local); `chore/geral` criada pelo Ângelo para trabalho que não muda regra de negócio (propus usá-la como branch da frente DevOps) | `develop` e `chore/geral` publicadas; falta confirmar `chore/geral` como branch da frente DevOps |
| D17 | Nutrientes mostrados no perfil nutrição | S1-04 / S2-10 | Quatro: calorias, gordura, carboidrato e proteína, além do açúcar já previsto. Colunas `carboidrato_g` e `proteina_g` no esquema de receitas | decidido em 29/11 (Ângelo); falta ele citar os nutrientes na issue #22 (eu não edito issues) |
| D18 | Campos do JSON do OCR | S1-10 | Decidido em 30/11 (Ângelo): saem preços, total, mercado e CNPJ do rótulo (minimização LGPD); fica só data, itens e chave de acesso; o gerador os mantém internamente para desenhar o cupom. A issue #11 e a S2-05 citam preço/total (edição das issues é do Ângelo) | decidido |
| D19 | Aparência do gerador (S1-10) | S1-10 | Decidido em 30/11 (Ângelo, com a análise de 3 notas reais feita pelo ChatGPT): 3 layouts de NFC-e; fontes livres versionadas no repo (DejaVu Sans Mono e Fira Mono); CPF falso e borrado em metade das notas; nota inteira em cada foto, largura 900 px e altura crescendo com os itens; distribuição de itens calibrada em 10 notas reais (mediana 6, máximo 30). Risco: ~30% das fotos do layout A passam de 1600 px de altura, e as reais são 9:16. Tratar no redimensionamento da entrada do Donut (S1-11) | decidido; risco confirmado em 01/12: cupons longos ficam com texto pequeno e o modelo não os lê (R6, 16+ itens: 4%); testar resolução maior na R7 |
| D20 | Onde mora a regra de **somar ao item existente** ao adicionar (hoje no prompt do Inventário; o `POST /despensa/itens` cria outra linha) | S2-14 / S3-04 | Função no serviço de despensa que a API e as tools usam, com nome normalizado; muda o que o app faz na validação da nota | aberto (revisor, 02/12); registrado como limitação |
| D21 | Custo do LLM no LangFuse: tarifa de pico ou de fora do pico | S2-15 / S3-12 | Cadastrar fora do pico e citar o limite superior (2×) na estimativa | proposto em 02/12, aguarda o cadastro |
| D22 | Provedor de nuvem para a produção | S3-10 / S3-11 | Azure: o grupo tem créditos de estudante. Desalocar a VM quando parada (só "parar" por dentro do sistema continua cobrando), orçamento com alerta e desligamento automático. As issues #37 e #38 citam AWS (edição das issues é do Ângelo) | decidido pelo grupo em 04/12 (Ângelo); registrar no Docs |
| D23 | Prazo e congelamento | replanejamento | Produção em 07/12 (demo). Congelar o código em 06/12 à noite com a tag `v1.0.0`, deixando 07/12 só para conferir, documentar e ensaiar | prazo decidido pelo Ângelo em 04/12; congelamento em 06/12 proposto; `CLAUDE.md` ainda diz 05/12 |

## Cortes possíveis (decisão do grupo, nesta ordem)
**Aceitos em 04/12 (Ângelo):** S3-10 com **CD manual** (workflow manual com script e teste de fumaça; economiza ~0,75) e **S3-01 mínima** (porteiro por lista fixa, sem confirmação no chat; economiza ~0,5). Registrar no Docs como limitação. Recusados por ora, porque o prazo de 07/12 fecha a conta: S3-09 dentro da S3-04, conjunto real com ~10 notas e avaliação final 15+15 (voltam se um gate falhar).

1. S3-07 segundo treino → vira "trabalho futuro" com a DAG 4 como gatilho. **Já fora do calendário.**
2. S3-06 DAG `qualidade_ocr` → versão mínima (taxa de correção + relatório), sem alerta. **Já fora do calendário** (entra só se sobrar tempo).
3. Curva de aprendizado com 2 pontos (500 e 2.000) em vez de 3. Sem economia: a curva já foi medida.
4. Comparação com `bge-reranker-base`. Fora do plano.
5. Deploy gerenciado na AWS (já está fora; manter só EC2).

Candidatos extras, só se um gate falhar (o Ângelo preferiu não cortar; cada um exige o ok dele): S3-05 DAG 3 sai (0,5); app mínimo, foto pela galeria (0,75); CD manual com script e teste de fumaça (0,75); avaliação com 15 + 15 perguntas (0,5); nutrição só por estimativa do LLM, reabrindo a decisão da TBCA (0,5).

Nunca cortar: modelo treinado e medido, multiagente funcionando, Airflow (DAGs 1 e 2 no mínimo), busca híbrida com re-rank medida, deploy demonstrável, Docs com métricas.

## Histórico
- 05/12: autenticação própria em `feat/app`: migração 003 preserva dados existentes na conta inicial; API com Argon2id, JWT HS256 e isolamento; app com cadastro/login, SecureStore e rotas protegidas. Suíte API: 106 passaram, 2 falharam em testes preexistentes de validade; 14 testes focados passaram; lint e TypeScript do app passaram. Sem commit/PR; falta teste manual e registrar a decisão no Docs.
- 04/12 (14h, `/replanejar`): prazo real é produção em 07/12 (congelamento proposto em 06/12 à noite); deploy na Azure por créditos de estudante (D22); cortes aceitos: CD manual e S3-01 mínima; folga ~1 bloco. Yan (DAGs) e Matheus (app) trabalhando localmente; gate em 05/12 à noite. HF conferido pela API: `ang3lol/despensa-ocr-donut` com tags `r3` a `r7` (a `r7` com `entrada.json`) e dataset `v1`, ambos privados.
- 04/12 (13h, `/status` completo): `fetch` de todas as branches. `develop` parada desde 02/12 14:43 (PR #54); `feature/agentes` 2 commits à frente (S2-15 e chat de terminal, 7a66b5e e b3c05ed) e `feature/ocr` 5 commits à frente (R6, R7, S2-04, S2-05), **sem PR nas duas**. Sem commits do Yan, do Rodrigo ou do Matheus desde 01/12: app (S1-05, S2-08) e dados (S2-09 a S2-12) sem nada no repositório. CI da `develop` verde. Gate de 03/12 à noite falhou. Issues: 16 fechadas (inclui a duplicada #1), 25 abertas. Recomendado `/replanejar` e abrir os dois PRs.
- 03/12: chat de terminal `python -m agentes.conversa` (commit b3c05ed) para conversar com o grafo real vendo rota, tools e traço. Sem outros commits.
- 02/12 (noite): S2-15 pronta em `feature/agentes` (rastreio por turno, sessão, tags, versões dos prompts), verificada no LangFuse. Pendência: preço do modelo no LangFuse para o custo. Pergunta do Ângelo: S2-03 fecha já (falta publicar r6/r7 no HF e abrir o PR da `feature/ocr`, 5 commits sem PR); S2-04 e S2-05 só com as notas reais.
- 02/12 (noite): S2-14 construída em etapas com o Ângelo (tools e agente de Inventário, agente de Receitas, supervisor com plano ordenado e `MemorySaver`), testada com modelo falso (CI) e com o DeepSeek real; `docs/agentes.md` escrito. Achado: filtros de tempo, categoria e calorias não filtram até a S2-11 e a S2-10 preencherem as colunas. Aguardando PR.
- 02/12 (tarde): S1-09 pronta em `feature/rag` (30 consultas + 31 conversas), aguarda revisão e PR. Banco local de receitas montado (6.405 receitas com vetores) no container `pg-teste-s207`, base `receitas`.
- 02/12 (manhã): S2-05 no sintético concluída (R7 no teste: itens 81%, nota 100% correta 57%); real depende da S2-04. Dados da API: decidido tratar data ausente como vazia na próxima etapa da API.
- 02/12 (manhã): R7 concluída (itens lidos 72%, +16 pontos sobre a R6). Causa das notas longas confirmada em boa parte (16+ itens: 14% → 35%; 21+: 4% → 23%). Custo no deploy medido: R7 usa 4,2 GB e ~4,2 s por nota no Mac; D11 passa a propor EC2 de 8 GB.
- 01/12 (23h, `/replanejar`): capacidade de 2 sessões/dia (~19 blocos) contra 20,75 de demanda. Sem cortes aceitos (preferência do Ângelo): S3-05, S3-06 e S3-07 ficam sem data, `[corte?]`. Alvos refeitos (S2-14 sem esperar a S2-13; S3-02 com nutrição simulada). Folga zero: integração e deploy em 05/12. Gates em 03/12 à noite e 05/12 de manhã.
- 01/12 (23h, `/replanejar`): PR #52 mergeado (S2-07 fechada, CI verde). S2-04: validador das notas reais commitado em `feature/ocr` (018b8d9). R7 treinando no Kaggle (código c8b5a2c). 27 issues abertas.
- 01/12 (noite, `/status`): PR #51 mergeado (S2-06 fechada, CI verde na `develop`). S1-11 e S2-01 passaram a [feito] (fechadas pelo PR #47, que o pipeline ainda mostrava em andamento). `feature/ocr` com 1 commit à frente (docs da R6); `feature/api` 8 commits atrás. Próximos: R7 (S2-03) e ingestão (S2-07).
- 01/12 (noite): R6 concluída (56% de itens lidos; curva 49/54/56). A hipótese de faltarem notas longas caiu; causa provável é o tamanho do texto. R4 e R5 publicadas no HF. PR da S2-06 aberto. S2-07 começou em `feature/api` (despensa pronta). Decisão: validade vazia por padrão; S2-06 antes da ingestão.
- 01/12 (tarde): PR #48 mergeado (S2-02 fechada). S2-03 preparada (notebook Kaggle, `treino/rodada.py`, retomada do download após 429). Rodrigo sem tempo para S1-03 e S1-04: ficam com o Ângelo; S1-05 com o Matheus. Chave DeepSeek do Yan para a S1-03.
- 01/12 (manhã): `/status`: PR #47 mergeado, #12 e #13 fechadas, CI verde. S2-02 commitada (e937896) aguardando publicação real no HF.
- 01/12 (madrugada): R3 da S1-11 terminou: JSON válido 95%, itens lidos 61%, decisão **seguir com o Donut** (critério combinado atingido). Yan fechou S1-06, S1-07 e S1-08 (PRs #44 a #46). S2-01 pronta em outra sessão (dataset v1 verificado). Registro dos experimentos em `docs/ocr-experimentos.md`.
- 01/12: S2-01 adiantada (a R3 treina no Colab em outra sessão): perfis de degradação leve/médio/forte e 9:16, divisão por faixa de sementes (1M/2M/3M) com verificação de vazamento (sementes, hash, chave de acesso, lista de itens). Sementes antigas geram as mesmas notas. v1 = 2000/250/250, 3 min 27 s.
- 30/11 (noite): `/status`: PR #43 (S1-10) mergeado na `develop`; issue #11 fechada; CI verde (3 jobs). Ângelo versionou `CLAUDE.md` e `.claude/` (commit 73eeebf, direto na `develop`) para os colegas usarem o mesmo harness. Nova regra: push depois de cada commit. S1-11 é a próxima.
- 30/11 (tarde): S1-10 pronta em `feature/ocr`: esquema, catálogo, gerador de conteúdo, composição em 3 layouts, desenho, degradação e comando de lote; job `OCR (lint e testes)` na CI; `docs/ocr-esquema.md`, `ocr-catalogo.md`, `ocr-gerador.md`. Pendentes do Ângelo: PR, aprovação do esquema na issue, colar docs no Docs.
- 30/11: Ângelo confirmou 4 nutrientes + açúcar (D17); notas reais sem desconto, cancelamento ou unidades fora das 7 (esquema do OCR mantido nesse ponto). S1-10 etapa 1 (esquema) pronta em `feature/ocr`.
- 29/11 (noite): S1-02 fechada pelo PR #42 (`chore/geral` → `develop`); CI v0 verde nas duas execuções. Diário atualizado.
- 29/11: S1-02 em andamento: Compose (db + api), /health com banco, README, docs/ e CI v0 escritos. Regras novas: conventional commits, poucos comentários, documentação contínua em `docs/`.
- 29/11: Ângelo mudou o fluxo (branch por frente → develop → main), sem mensagens a colegas, etapas pequenas com porquê. Harness atualizado.
- 27/11: harness reestruturado; pipeline criado a partir das issues #2 a #41.
