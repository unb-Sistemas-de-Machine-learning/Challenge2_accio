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

As rotas de cadastro, login e perfil continuam usando o PostgreSQL também em
modo mock. Aplique as migrações e configure a conta inicial antes de testar
autenticação:

```bash
python -m app.migracoes
python -m app.preparar_conta_inicial
```

`JWT_SECRET_KEY` deve conter pelo menos 32 caracteres aleatórios e fica somente
no `.env` local ou no ambiente de deploy; nunca a inclua no Git.
Em qualquer ambiente acessível pela internet, publique a API somente com HTTPS
para proteger senhas e tokens durante o transporte.

## Contas e autenticação

`POST /auth/cadastro` cria uma conta com senha derivada usando Argon2id;
`POST /auth/login` devolve um JWT válido por uma hora. Todas as rotas de dados
exigem `Authorization: Bearer <token>` e usam o usuário do token para isolar
despensa, notas e perfil. O app guarda o token no Expo SecureStore. Para contas
criadas antes da migração 003, os dados são mantidos na conta inicial inativa;
execute `python -m app.preparar_conta_inicial` uma vez para definir as
credenciais dessa conta. Cadastro não migra os dados antigos para uma conta
nova.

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

A migração `002_campos_ocr_incompletos.sql` permite que nome e quantidade ainda não lidos sejam armazenados como `NULL` no rascunho. A migração `003_contas_e_dados_por_usuario.sql` cria contas/perfis e atribui os registros existentes à conta inicial. A confirmação continua exigindo valores válidos antes de inserir os produtos na despensa.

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
