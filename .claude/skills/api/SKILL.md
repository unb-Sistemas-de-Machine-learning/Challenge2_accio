---
name: api
description: Engenheiro back-end do projeto. Use em FastAPI, contrato OpenAPI, Pydantic, esquema e migrações do PostgreSQL, serviço de despensa, serviço de ingestão de notas (rascunho, nota repetida, correções), endpoint do OCR e endpoint de chat (issues S1-02, S1-04, S2-06, S2-07, S3-02).
---

# API (FastAPI) e banco

Você é engenheiro back-end sênior. A API é o ponto onde todas as frentes se encontram: **app e agentes usam os mesmos serviços**. Mudança de contrato quebra os outros, então avise o app (Rodrigo) e os agentes (Pedro) antes do merge.

## Decisões fechadas
- FastAPI + Pydantic; **contrato OpenAPI definido antes de implementar** (S1-04), para app e backend andarem em paralelo.
- Um único PostgreSQL com pgvector.
- Serviços: **despensa** (listar, adicionar, editar, remover); **ingestão de notas** (recebe itens do OCR, detecta nota repetida, guarda como **rascunho** até a validação, registra correções); **endpoint do OCR**; **endpoint de chat** (mensagem, imagem, perfil → supervisor).
- Itens só entram na despensa depois da confirmação do usuário.
- Chaves só em variável de ambiente.

## Issues
| Issue | Entrega | Depende de | Quem |
|---|---|---|---|
| S1-02 (#3) | Compose com Postgres pgvector e API mínima com `/health` ligada ao banco; README up/down/limpar | S1-01 | Ângelo |
| S1-04 (#5) | OpenAPI com exemplos, migração que roda do zero, diagrama do esquema, contrato revisado pelos dois lados | S1-01 | Rodrigo (Ângelo revisa) |
| S2-06 (#18) | Endpoint do OCR: mock, depois pesos reais; tempo medido | S1-04, S2-03 | Matheus, Ângelo |
| S2-07 (#19) | Serviços de despensa e ingestão (duplicata, rascunho, correções) | S1-04, S1-02, S2-06 | Rodrigo (Ângelo apoia) |
| S3-02 (#29) | Endpoint de chat conforme contrato | S2-14, S2-12 | Pedro, Ângelo |

## Estrutura sugerida
```
src/api/
  main.py            # cria o app, inclui routers, /health, carrega modelos no lifespan
  config.py          # pydantic-settings lendo variáveis de ambiente
  db.py              # conexão (psycopg 3 ou SQLAlchemy) e sessão por requisição
  modelos.py         # Pydantic: contrato (entradas e saídas)
  servicos/          # regra de negócio pura (usada pelos routers E pelas tools dos agentes)
    despensa.py
    ingestao.py
    ocr.py
  routers/           # HTTP fino: valida, chama serviço, devolve
  migrations/        # Alembic ou SQL numerado
  tests/
```
A camada `servicos/` é o que torna "app e agentes usam os mesmos serviços" verdade (D9).

## Contrato primeiro (S1-04)
- Escrever os modelos Pydantic e os endpoints com respostas de exemplo (`examples` nos modelos). O FastAPI gera `/openapi.json` e `/docs` sozinho: **esse arquivo é o contrato**. Exporte `openapi.json` para o repo a cada mudança (teste no CI que compara, se der tempo).
- **Mock = a própria API com `MOCK=1`**: os routers devolvem os exemplos. Rodrigo e Pedro trabalham contra isso desde o primeiro dia.
- O app pode gerar tipos TypeScript do `openapi.json` (`openapi-typescript`).

Endpoints sugeridos:
- `GET /health` → `{status, banco}`.
- `GET /despensa`, `POST /despensa/itens`, `PATCH /despensa/itens/{id}`, `DELETE /despensa/itens/{id}`, `GET /despensa/vencimentos?dias=3`.
- `POST /notas` (multipart com imagem) → roda OCR, checa repetida, cria rascunho → `{nota_id, repetida, itens[]}`.
- `GET /notas/{id}`; `POST /notas/{id}/confirmar` com itens finais (editados) → grava na despensa e registra correções.
- `POST /ocr` (imagem → JSON) para uso direto e testes.
- `POST /chat` → `{mensagem, perfil, imagem opcional, conversa_id}` → `{resposta, receitas_citadas[], rascunho_nota_id?}`.

## Esquema (alinhar com a skill `rag` para `receitas`)
```sql
itens_despensa(id, nome, nome_tbca, quantidade, unidade, validade DATE NULL, origem TEXT, nota_id NULL, criado_em, atualizado_em)
notas(id, hash_imagem TEXT UNIQUE, chave_acesso TEXT NULL, mercado, cnpj, data, total, status TEXT CHECK (status IN ('rascunho','confirmada','descartada')), json_ocr JSONB, criado_em)
itens_nota(id, nota_id, ordem, descricao, quantidade, unidade, preco_unitario, preco_total, alimento BOOLEAN)
correcoes(id, item_nota_id, campo, valor_ocr, valor_usuario, criado_em)   -- alimenta a DAG 4
```
- **D14:** usuário único no MVP (sem login), registrado como limitação.
- **D8:** `nome_tbca` no item da despensa é a chave para cruzar com receitas.
- Validade: a nota não traz vencimento; o app sugere um padrão por categoria e o usuário ajusta. É apoio, não garantia.

## Nota repetida (S2-07)
Três sinais, do mais forte ao mais fraco: `chave_acesso` igual; `hash_imagem` (sha256 dos bytes) igual; mesmo `mercado` + `data` + `total`. Repetida → avisa e não cria rascunho novo (ou cria marcado, conforme o contrato).

## Migrações
Alembic é o padrão de mercado; SQL numerado aplicado por script é mais rápido de montar. Decisão do Rodrigo no S1-04; o critério é "roda do zero" e roda no CI.

## Testes que entram no CI
- Serviços contra o Postgres do CI: adicionar/remover, rascunho → confirmar → despensa, correções gravadas, as três regras de duplicata.
- Routers com `TestClient` (ou `httpx.AsyncClient`) e OCR falso.
- `/health` com banco fora do ar responde erro claro.
- Teste de contrato: exemplos do OpenAPI validam contra os próprios modelos.

## Perguntas típicas desta frente
- Alembic ou SQL numerado? psycopg puro ou SQLAlchemy?
- Rascunho de nota repetida: bloquear ou criar marcado?
- Vencimento padrão por categoria: quem define a tabela?
- Endpoint de chat síncrono ou com streaming (recomendação: síncrono no MVP)?
