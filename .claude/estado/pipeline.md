# Pipeline do projeto (plano vivo)

Mantido pelo Claude. A verdade é o repositório: ao começar cada sessão, sincronize este arquivo com issues, PRs e CI.
Última sincronização local: 05/12/2026 (`feat/app`; autenticação própria implementada localmente; sem commit ou PR).

Status usados: `[feito]` `[andamento]` `[pendente]` `[bloqueado]` `[corte?]` (candidato a corte, decisão do grupo).

## Agora

- **Autenticação própria** implementada localmente em `feat/app`: migração 003, Argon2id/JWT de 1 h, isolamento por conta e sessão Expo SecureStore.
- Verificação: 106 testes da API passaram e 2 falharam em testes preexistentes de validade; 14 testes focados em autenticação/inicialização passaram; lint e TypeScript do app passaram.
- Ainda sem commit/PR. Antes do teste manual: configurar `JWT_SECRET_KEY` no `.env`, aplicar migrações e executar `python -m app.preparar_conta_inicial` para preservar os dados antigos.
- Não expor a API por HTTP; HTTPS é obrigatório em acesso público. A decisão de autenticação também precisa ser copiada para o Docs do grupo.
- Próximo: validar cadastro/login pelo app contra a API local; manter os dois testes de validade como pendência separada.

## Fluxo de branches (decisão do Ângelo, 29/11)
`main` (validada) ← `develop` (integração) ← `chore/geral` (DevOps), `feature/ocr`, `feature/agentes`, `feature/airflow`, `feature/rag`, `feature/api`, `feature/app`. Colegas só dão suporte; o avanço é Ângelo + Claude, uma etapa de cada vez com o porquê.

## Realidade do prazo

Hoje é 27/11 (fim da sprint 2) e só a S1-01 está fechada. O congelamento é 05/12. O plano abaixo comprime S1 e S2 em 27/11 a 02/12 e deixa 03/12 a 05/12 para integração e entrega. Se uma etapa do caminho crítico atrasar mais de um dia, rode `/replanejar`.

**Caminho crítico** (o que, se atrasar, atrasa a entrega):
S1-02 → S1-10 → S1-11 (gate do Donut) → S2-01 → S2-03 (treino) → S2-06 (OCR na API) → S3-01 (tool de nota) → S3-04 (integração) → S3-08/S3-10/S3-11 (deploy) → S3-14 (demo).

Segundo caminho crítico (receitas): S1-02 + S1-04 → S1-06 → S1-08 → S2-14 (agentes) → S3-02 → S3-04.

## Etapas

Colunas: código (número no GitHub) | o quê | quem | depende de | alvo | status | evidência (branch, PR, data).

### Etapa 0. Fundação (27 a 29/11)
| Issue | O quê | Quem | Depende de | Alvo | Status | Evidência |
|---|---|---|---|---|---|---|
| S1-01 (#2) | Repo e GitHub Project | Ângelo | nada | 22/11 | [feito] | estrutura na main |
| S1-02 (#3) | Compose: Postgres pgvector + FastAPI `/health` | Ângelo | S1-01 | 28/11 | [feito] | PR #42, 29/11 (1 dia de atraso); CI verde na develop |
| CI v0 (sem issue; vai no PR do S1-02, citar S3-10) | Workflow de PR: ruff, pytest, varredura de segredos | Ângelo | S1-02 | 28/11 | [feito] | PR #42, 29/11; falta exigir os checks no ruleset |
| S1-03 (#4) | LLM por API + LangFuse Cloud | Pedro, Ângelo | S1-01 | 28/11 | [pendente] | |
| S1-04 (#5) | Contrato OpenAPI + esquema do banco | Rodrigo (Ângelo revisa) | S1-01 | 29/11 | [pendente] | |

### Etapa 1. OCR, caminho crítico (28/11 a 01/12)
| Issue | O quê | Quem | Depende de | Alvo | Status | Evidência |
|---|---|---|---|---|---|---|
| S1-10 (#11) | Esquema JSON da nota + gerador sintético | Ângelo, Matheus | S1-03 | 29/11 | [andamento] | código pronto em `feature/ocr` (30/11); falta PR → `develop`. Critério "LLM gera as notas" atendido por D3: o LLM gerou o catálogo uma vez |
| S1-11 (#12) | Gate: Donut + LoRA aprende o formato com 50 notas? | Ângelo, Matheus | S1-10 | 29/11 | [pendente] | |
| S2-01 (#13) | Dataset v1 (2 a 3 mil) + divisão treino/val/teste | Ângelo, Matheus | S1-10 | 30/11 | [pendente] | |
| S2-02 (#14) | Versionar dataset e pesos fora do Git | Ângelo, Matheus | S2-01 | 30/11 | [pendente] | |
| S2-03 (#15) | Primeiro fine-tuning + curva (500/1.000/2.000) | Ângelo, Matheus | S1-11, S2-01 | 01/12 | [pendente] | |
| S2-04 (#16) | ~20 notas reais borradas e anotadas (só teste) | Matheus, Ângelo | S1-10 | 01/12 | [pendente] | |

### Etapa 2. Dados e RAG (Yan; 28/11 a 02/12)
| Issue | O quê | Quem | Depende de | Alvo | Status | Evidência |
|---|---|---|---|---|---|---|
| S1-07 (#8) | Airflow no Compose (perfil) | Yan (Ângelo no ambiente) | S1-02 | 29/11 | [pendente] | |
| S1-06 (#7) | Explorar RecipeNLG Lite e carregar no Postgres | Yan | S1-04, S1-02 | 29/11 | [pendente] | |
| S1-08 (#9) | Embeddings, índices e busca híbrida com RRF | Yan | S1-06 | 30/11 | [pendente] | |
| S2-09 (#21) | Padronizar ingredientes + DAG `ingestao_receitas` | Yan | S1-06, S1-07 | 01/12 | [pendente] | |
| S2-10 (#22) | Nutrição com TBCA | Yan | S1-06 | 01/12 | [pendente] | |
| S2-11 (#23) | Culinária, categoria e tempo de preparo | Yan | S1-06 | 01/12 | [pendente] | |
| S2-12 (#24) | DAG `enriquecimento_receitas` | Yan | S1-08, S2-09, S2-10, S2-11 | 02/12 | [pendente] | |

### Etapa 3. Serviços e app (29/11 a 02/12)
| Issue | O quê | Quem | Depende de | Alvo | Status | Evidência |
|---|---|---|---|---|---|---|
| S1-05 (#6) | Esqueleto do app com Expo | Rodrigo | S1-01 | 29/11 | [pendente] | |
| S2-06 (#18) | OCR na API (mock primeiro, pesos reais depois) | Matheus, Ângelo | S1-04, S2-03 | mock 30/11, real 02/12 | [pendente] | |
| S2-07 (#19) | Serviços de despensa e ingestão | Rodrigo (Ângelo apoia) | S1-04, S1-02, S2-06 | 01/12 | [pendente] | |
| S2-08 (#20) | Telas Despensa, Enviar nota, Validação | Rodrigo | S1-05, S2-07 | 02/12 | [pendente] | |

### Etapa 4. Agentes (29/11 a 03/12)
| Issue | O quê | Quem | Depende de | Alvo | Status | Evidência |
|---|---|---|---|---|---|---|
| S1-09 (#10) | Conjuntos de avaliação do RAG (~30) e dos agentes (~30) | Pedro, Ângelo | S1-06 | 30/11 | [pendente] | |
| S2-13 (#25) | Avaliar RAG: vetorial, híbrido, híbrido + re-rank | Pedro, Ângelo | S1-08, S1-09 | 01/12 | [pendente] | |
| S2-14 (#26) | Supervisor + Inventário + Receitas | Pedro, Ângelo | S1-03, S1-08, S2-13, S2-07 | 02/12 | [pendente] | |
| S2-15 (#27) | LangFuse nos agentes | Pedro, Ângelo | S1-03, S2-14 | 02/12 | [pendente] | |
| S3-01 (#28) | Tool de nota + porteiro no Inventário | Pedro, Ângelo | S2-07, S2-14, S2-06 | 03/12 | [pendente] | |
| S3-02 (#29) | Perfis prático/nutrição + endpoint de chat | Pedro, Ângelo | S2-14, S2-12 | 03/12 | [pendente] | |
| S3-03 (#30) | Telas Chat e Perfil | Rodrigo | S2-08, S3-02 | 03/12 | [pendente] | |

### Etapa 5. Integração, entrega e operação (02 a 06/12)
| Issue | O quê | Quem | Depende de | Alvo | Status | Evidência |
|---|---|---|---|---|---|---|
| S2-05 (#17) | Medir OCR: sintético e real separados | Matheus, Ângelo | S2-03, S2-04 | 02/12 | [pendente] | |
| S3-05 (#32) | DAG `geracao_notas_sinteticas` (embrulha o gerador) | Yan | S2-01, S2-02 | 02/12 | [pendente] | |
| S3-08 (#35) | Dockerfiles + Compose de deploy | Ângelo | S2-06, S3-03 | 03/12 | [pendente] | |
| S3-09 (#36) | Testes automatizados (cada PR traz os seus; aqui o ponta a ponta) | Ângelo | S3-04 | contínuo, fecha 04/12 | [pendente] | |
| S3-04 (#31) | Integração fim a fim sem mocks | Ângelo | S3-01, S3-03, S2-06 | 04/12 | [pendente] | |
| S3-10 (#37) | CI/CD completo (build, ECR, deploy) | Ângelo | S3-08, S3-09 | CI desde 28/11, CD 04/12 | [pendente] | |
| S3-11 (#38) | AWS: EC2 + alarme de custo + desligamento | Ângelo | S3-10 | 04/12 | [pendente] | |
| S3-12 (#39) | Avaliação final dos agentes, custo e latência | Pedro, Ângelo | S3-04, S1-09, S2-15 | 04/12 | [pendente] | |
| S3-06 (#33) | DAG `qualidade_ocr` | Yan | S2-07 | 04/12 | [corte?] versão mínima | |
| S3-07 (#34) | Segundo treino do OCR | Matheus, Ângelo | S2-05, S3-05 | 04/12 | [corte?] | |
| S3-13 (#40) | Docs completo (métricas, riscos, limitações) | Ângelo | S2-05, S2-13, S3-07, S3-12 | 05/12 | [pendente] | |
| S3-14 (#41) | Roteiro, ensaio, vídeo reserva, tag `v1.0.0` | Ângelo | S3-04, S3-11, S3-13 | 05 e 06/12 | [pendente] | |

## Esteira DevOps (evolui junto com o código)

A ideia é *shift-left*: a CI nasce no primeiro PR com código e cresce a cada etapa, em vez de ser montada só no fim (S3-10).

| Versão | O que a esteira faz | Gatilho | Entra junto com | Status |
|---|---|---|---|---|
| CI v0 | ruff (lint e formato), pytest, varredura de segredos | pull_request e push na main | S1-02 | [feito] |
| CI v1 | Testes com Postgres pgvector como *service container*; `docker compose config`; build da imagem da API sem publicar | pull_request | S1-02 / S1-06 | [pendente] |
| CI v2 | Job do app (instalação, checagem de tipos, lint) só quando `src/app` muda | pull_request | S1-05 | [pendente] |
| CD v1 | Build e push das imagens no ECR com tag do commit, autenticação OIDC (sem chave fixa) | push na main | S3-08 / S3-10 | [pendente] |
| CD v2 | Deploy na EC2 (manual, `workflow_dispatch`, porque a máquina fica desligada) + teste de fumaça no `/health` | manual | S3-11 | [pendente] |
| Release | Tag `v1.0.0`, release notes, código congelado | manual em 05/12 | S3-14 | [pendente] |
| Operação | Alarme de orçamento, desligamento agendado, LangFuse, painel do Airflow, logs | contínuo | S3-11, S2-15 | [pendente] |

## Foco do Ângelo por dia (proposta; ajustar com `/replanejar`)
- **27/11 (sex):** S1-02 + CI v0. Mensagens para Rodrigo (S1-04), Matheus (S2-04) e Pedro (S1-03).
- **28/11 (sáb):** S1-03 com Pedro; S1-10 (esquema e gerador).
- **29/11 (dom):** S1-11 no Colab (gate); começar S2-01.
- **30/11 (seg, aula):** S2-01 e S2-02; disparar S2-03 no Colab; S2-06 com mock. Checkpoint com os professores.
- **01/12 (ter):** acompanhar treino; apoiar S2-07; S1-09 e S2-13 com Pedro.
- **02/12 (qua, aula):** S2-14 e S2-15; S2-06 com pesos reais; S2-05.
- **03/12 (qui):** S3-01, S3-02, S3-08.
- **04/12 (sex):** S3-04, S3-10 (CD), S3-11, S3-12.
- **05/12 (sáb):** S3-13, tag e congelamento.
- **06/12 (dom):** ensaio e vídeo reserva (S3-14).

## Decisões pendentes e riscos técnicos (levar às perguntas na hora certa)

| # | Assunto | Quando decidir | Recomendação do Claude | Status |
|---|---|---|---|---|
| D1 | Crédito de API do LLM (ChatGPT Plus não inclui API) | S1-03 | Confirmar já; sem crédito, nada de gerador nem agentes | aberto |
| D2 | O OCR devolve a descrição **como impressa** ("LEITE INT PARM 1L") ou já normalizada ("leite integral")? | S1-10 | Como impressa + campos estruturados; normalização fica no Inventário/API. O modelo aprende a ler, não a interpretar | decidido em 30/11 (Ângelo): como impressa; a normalização futura pode ser tabela de correspondência ou tarefa de DAG |
| D3 | Gerador: LLM por nota (caro, lento) ou LLM gera **uma vez** um catálogo de produtos com abreviações e o código sorteia as notas? | S1-10 | Catálogo uma vez + sorteio com semente: barato, reprodutível, total sempre bate | decidido e feito em 30/11: catálogo gerado na sessão (185 produtos-base, ~5,4 mil descrições), sem crédito de API (D1 segue aberto para os agentes) |
| D4 | Ponto de partida do Donut: `donut-base` ou o checkpoint já ajustado em cupons (CORD v2)? | S1-11 | Testar o de CORD v2 primeiro (já conhece cupom) | aberto |
| D5 | Se o LoRA não aprender o formato em 50 notas: fine-tuning completo do decoder ou plano B (PaddleOCR + LLM)? | S1-11 | Tentar fine-tuning completo do decoder antes do plano B; cabe numa T4 com fp16 | aberto |
| D6 | Onde guardar dataset e pesos (S2-02) | S2-02 | Hugging Face Hub privado (grátis, baixa fácil no Colab, versiona por tag) | aberto |
| D7 | **Idioma da busca**: receitas em inglês, usuário pergunta em português, re-rank MiniLM é só inglês | S1-08 | Agente de Receitas reescreve a consulta em inglês antes da tool; embeddings e tsvector em inglês | aberto |
| D8 | **Vocabulário de ingredientes**: despensa em português (da nota) e receitas em inglês. Como `cruzar_com_despensa` casa os dois? | S1-04 / S2-10 | Usar o nome da TBCA (português) como chave canônica dos dois lados: ingrediente EN → TBCA no enriquecimento; item da nota → TBCA na ingestão | aberto |
| D9 | Agentes chamam os serviços por HTTP ou em processo (mesmo FastAPI)? | S2-14 | Em processo (camada de serviço compartilhada): sem rede interna, mesma regra de negócio | aberto |
| D10 | Uma imagem Docker (API + agentes + OCR) ou várias? | S3-08 | Uma imagem `api` com PyTorch CPU: cabe numa EC2 só e economiza memória | aberto |
| D11 | Tamanho da EC2 | S3-11 | Pelo menos 4 GB de RAM (Donut + cross-encoder + Postgres); ligada só em teste e demo | aberto |
| D12 | Proteção da `main` e `develop` | S1-02 | Feito em 29/11: ruleset `proteger-main` ativo (sem bypass; bloqueia delete e force push; exige PR). Falta exigir o check da CI quando ela existir | parcial |
| D13 | TBCA: licença e forma de obter | S2-10 | Plano B TACO se a TBCA não permitir uso ou download | aberto |
| D14 | Contas no MVP (autenticação própria) | S1-04 / S3-03 | Cadastro e login na API, Argon2id, JWT de 1 h e token no SecureStore; sem e-mail ou renovação nesta etapa | decidido e implementado localmente em 05/12/2026; teste manual e Docs do grupo pendentes |
| D15 | `Closes #n` só fecha issue em PR para a branch padrão | S1-02 | `develop` é a branch padrão desde 29/11 | decidido e feito |
| D16 | Nome da branch de integração | S1-02 | `develop` (criada local); `chore/geral` criada pelo Ângelo para trabalho que não muda regra de negócio (propus usá-la como branch da frente DevOps) | `develop` e `chore/geral` publicadas; falta confirmar `chore/geral` como branch da frente DevOps |
| D17 | Nutrientes mostrados no perfil nutrição | S1-04 / S2-10 | Quatro: calorias, gordura, carboidrato e proteína, além do açúcar já previsto. Colunas `carboidrato_g` e `proteina_g` no esquema de receitas | decidido em 29/11 (Ângelo); falta ele citar os nutrientes na issue #22 (eu não edito issues) |
| D18 | Campos do JSON do OCR | S1-10 | Decidido em 30/11 (Ângelo): saem preços, total, mercado e CNPJ do rótulo (minimização LGPD); fica só data, itens e chave de acesso; o gerador os mantém internamente para desenhar o cupom. A issue #11 e a S2-05 citam preço/total (edição das issues é do Ângelo) | decidido |
| D19 | Aparência do gerador (S1-10) | S1-10 | Decidido em 30/11 (Ângelo, com a análise de 3 notas reais feita pelo ChatGPT): 3 layouts de NFC-e; fontes livres versionadas no repo (DejaVu Sans Mono e Fira Mono); CPF falso e borrado em metade das notas; nota inteira em cada foto, largura 900 px e altura crescendo com os itens; distribuição de itens calibrada em 10 notas reais (mediana 6, máximo 30). Risco: ~30% das fotos do layout A passam de 1600 px de altura, e as reais são 9:16. Tratar no redimensionamento da entrada do Donut (S1-11) | decidido; risco aberto |

## Cortes possíveis (decisão do grupo, nesta ordem)
1. S3-07 segundo treino → vira "trabalho futuro" com a DAG 4 como gatilho.
2. S3-06 DAG `qualidade_ocr` → versão mínima (taxa de correção + relatório), sem alerta.
3. Curva de aprendizado com 2 pontos (500 e 2.000) em vez de 3.
4. Comparação com `bge-reranker-base`.
5. Deploy gerenciado na AWS (já está fora; manter só EC2).

Nunca cortar: modelo treinado e medido, multiagente funcionando, Airflow (DAGs 1 e 2 no mínimo), busca híbrida com re-rank medida, deploy demonstrável, Docs com métricas.

## Histórico
- 05/12: autenticação própria em `feat/app`: migração 003 preserva dados existentes na conta inicial; API com Argon2id, JWT HS256 e isolamento; app com cadastro/login, SecureStore e rotas protegidas. Suíte API: 106 passaram, 2 falharam em testes preexistentes de validade; 14 testes focados passaram; lint e TypeScript do app passaram. Sem commit/PR; falta teste manual e registrar a decisão no Docs.
- 30/11 (tarde): S1-10 pronta em `feature/ocr`: esquema, catálogo, gerador de conteúdo, composição em 3 layouts, desenho, degradação e comando de lote; job `OCR (lint e testes)` na CI; `docs/ocr-esquema.md`, `ocr-catalogo.md`, `ocr-gerador.md`. Pendentes do Ângelo: PR, aprovação do esquema na issue, colar docs no Docs.
- 30/11: Ângelo confirmou 4 nutrientes + açúcar (D17); notas reais sem desconto, cancelamento ou unidades fora das 7 (esquema do OCR mantido nesse ponto). S1-10 etapa 1 (esquema) pronta em `feature/ocr`.
- 29/11 (noite): S1-02 fechada pelo PR #42 (`chore/geral` → `develop`); CI v0 verde nas duas execuções. Diário atualizado.
- 29/11: S1-02 em andamento: Compose (db + api), /health com banco, README, docs/ e CI v0 escritos. Regras novas: conventional commits, poucos comentários, documentação contínua em `docs/`.
- 29/11: Ângelo mudou o fluxo (branch por frente → develop → main), sem mensagens a colegas, etapas pequenas com porquê. Harness atualizado.
- 27/11: harness reestruturado; pipeline criado a partir das issues #2 a #41.
