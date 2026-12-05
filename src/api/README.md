# api

Camada de **API** do projeto. O app e os agentes chamam **os mesmos serviços** daqui.

## O que vai ficar aqui
- **Contrato OpenAPI** (definido *antes* de implementar, issue S1-04). Quem não roda tudo usa respostas simuladas conforme esse contrato.
- **Serviço de despensa:** consultar e atualizar itens.
- **Serviço de ingestão de notas:** rascunho, detecção de nota repetida e correções do usuário.
- **Endpoint do OCR:** recebe a imagem e devolve o JSON da nota (modelo vem de `src/ocr`).
- **Endpoint de chat:** entrada para o supervisor de `src/agents`.
- **Esquema do banco** e migrações (PostgreSQL).

## Contrato e modo mock
O contrato está em `openapi.json` (gerado do código) e descrito em [`docs/api-contrato.md`](../../docs/api-contrato.md). Com `MOCK=1`, a API responde com os exemplos do contrato:

```bash
MOCK=1 uvicorn app.main:app --port 8000   # documentação em http://localhost:8000/docs
python -m app.exportar_openapi            # regenera o openapi.json depois de mudar o contrato
```

## OCR real
Com `OCR_REVISAO` (tag dos pesos no Hugging Face), a API carrega o Donut na subida e `POST /ocr` lê a foto de verdade. Precisa do código de `src/ocr` e de `torch`, `transformers` e `peft` instalados (a imagem Docker ainda não os tem). Detalhes em [`docs/ocr-inferencia.md`](../../docs/ocr-inferencia.md).

```bash
PYTHONPATH=../ocr OCR_REVISAO=r3 uvicorn app.main:app --port 8000
```

## Esquema e migrações
Tabelas da despensa e das notas em `migrations/` (SQL numerado), descritas em [`docs/api-esquema.md`](../../docs/api-esquema.md). Aplicar:

```bash
DATABASE_URL=postgresql://... python -m app.migracoes
```

A migração `002_campos_ocr_incompletos.sql` permite que nome e quantidade ainda não lidos sejam armazenados como `NULL` no rascunho. A confirmação continua exigindo valores válidos antes de inserir os produtos na despensa.

Os testes com banco usam `TEST_DATABASE_URL` (sem ela, são ignorados).
O `requirements-dev.txt` inclui `httpx2` para o `TestClient` da versão atual do Starlette; `opentelemetry-api` é fixado em `1.45.0` para compatibilidade com a telemetria do FastAPI.

## Ferramentas
- Python e **FastAPI** (gera a documentação OpenAPI automaticamente).
- **Pydantic** para validar entradas e saídas.
- **PostgreSQL** (um único, com pgvector).
- **pytest** para testes.

## Frente
API (Rodrigo). Ambiente e integração: Ângelo. Consumidores: app e agentes (Pedro).

## Regras
- Mudou o contrato? Avise o app e os agentes antes do merge.
- Nunca colocar chaves de API no código. Use variáveis de ambiente.
