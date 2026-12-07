# API: contrato OpenAPI (S1-04)

O contrato foi escrito **antes** da implementação, para o app e os agentes avançarem em paralelo. A fonte é o código ([`src/api/app/modelos.py`](../src/api/app/modelos.py) e os roteadores); o arquivo [`src/api/openapi.json`](../src/api/openapi.json) é gerado dele e fica no repositório. A interface navegável está em `/docs` com a API de pé.

## Modo mock

Com `MOCK=1` (variável de ambiente), cada rota responde com o **exemplo do contrato**, sem banco nem OCR. Sem `MOCK`, a despensa, as notas e o `/ocr` usam o banco e o OCR reais (S2-06 e S2-07); o chat usa os agentes quando `AGENTES_LIGADOS=1` (S3-02; ver [`agentes.md`](agentes.md#perfis-e-o-endpoint-de-chat-s3-02)) e responde `501` com `codigo: nao_implementado` sem essa variável.

```bash
# local
cd src/api && MOCK=1 uvicorn app.main:app --port 8000

# Docker Compose: o arquivo de sobreposição liga o modo mock
docker compose -f compose.yaml -f compose.mock.yaml up --build api
```

O mock do chat devolve uma receita de exemplo fixa; os valores nutricionais são estimativas por porção. Fora do modo mock, com `AGENTES_LIGADOS=1`, a resposta vem do supervisor, e as receitas citadas são montadas com os números do acervo.

## Rotas

| Método e rota | Para quê | Autenticação | Resposta |
|---|---|---|---|
| `GET /health` | Saúde da API e do banco | Pública | `200` ou `503` |
| `POST /auth/cadastro` | Cria uma conta e devolve uma sessão | Pública | `201` `SessaoDeConta`; `409` se e-mail já existe |
| `POST /auth/login` | Valida e-mail/senha e devolve uma sessão | Pública | `200` `SessaoDeConta`; `401` se as credenciais são inválidas |
| `GET /auth/me` | Consulta a conta da sessão atual | Bearer | `200` `ContaPublica` |
| `GET /perfil` | Lê modo, alergias/aversões e preferências da conta | Bearer | `200` `PerfilDoUsuario` |
| `PUT /perfil` | Salva o perfil da conta | Bearer | `200` `PerfilDoUsuario` |
| `GET /despensa` | Itens da despensa da conta | Bearer | `200` lista de `ItemDespensa` |
| `GET /despensa/vencimentos?dias=3` | Itens da conta que vencem na janela | Bearer | `200` lista |
| `POST /despensa/itens` | Adiciona item à mão na conta | Bearer | `201` `ItemDespensa` |
| `PATCH /despensa/itens/{id}` | Edita nome, correspondência TBCA, quantidade e unidade | Bearer | `200` |
| `DELETE /despensa/itens/{id}` | Remove item da conta | Bearer | `204` |
| `POST /notas` | **Envia a foto** (multipart, campo `imagem`): lê com o OCR e cria rascunho da conta | Bearer | `201` `RascunhoDeNota`; `200` se a nota já foi enviada naquela conta |
| `GET /notas/{id}` | Consulta rascunho pertencente à conta | Bearer | `200` |
| `POST /notas/{id}/confirmar` | Grava os itens finais na despensa da conta e registra as correções | Bearer | `200` `NotaConfirmada` |
| `POST /notas/{id}/descartar` | Descarta rascunho da conta | Bearer | `200` |
| `POST /ocr` | Só lê a imagem, sem gravar (testes e uso direto). Com `OCR_REVISAO` usa o modelo real ([`ocr-inferencia.md`](ocr-inferencia.md)) | Bearer | `200` `NotaLida` |
| `POST /chat` | Mensagem ao supervisor, resposta síncrona | Bearer | `200` `RespostaDeChat` |

As rotas marcadas **Bearer** exigem `Authorization: Bearer <access_token>`. O
token é assinado pela API e expira em uma hora. `GET /health`, cadastro e login
são públicos; cadastro/login não exigem que o app envie senha em chamadas
posteriores, apenas o token de acesso.

## Fluxo da nota

1. O app envia a foto em `POST /notas`. A API lê com o OCR, checa se a nota já foi enviada e grava um **rascunho**. A resposta traz o `nota_id`, o aviso `repetida` e os itens lidos.
2. Se `repetida = true`, nenhum rascunho novo é criado e a resposta é `200` (não `201`). `nota_id` e `nota_repetida_id` apontam para a nota que já existe, com os itens dela, e o app avisa o usuário. A nota existente pode estar em rascunho ou já confirmada. Como a detecção funciona está em [`api-esquema.md`](api-esquema.md).
3. O modal da Despensa mostra os itens do rascunho. Nome ou quantidade que o OCR não leu ficam nulos e precisam ser preenchidos se o item for mantido; itens completos já são aceitos e podem ser removidos. **Concluir** envia a lista final para `POST /notas/{id}/confirmar`; item do OCR que ficou fora da lista conta como removido. `data` e `chave_acesso` são preservados.
4. Os itens entram na despensa só nesse momento, e cada diferença em relação ao OCR vira uma correção (alimenta a DAG `qualidade_ocr`).

## Erros

Todo erro tem o mesmo formato: `{"codigo": "...", "detalhe": "..."}`.

| Status | Quando | Códigos |
|---|---|---|
| `401` | Token ausente, inválido/expirado, conta inativa ou credenciais de login inválidas | `nao_autenticado`, `token_invalido`, `conta_indisponivel`, `credenciais_invalidas` |
| `404` | Item ou nota não existe | `nota_nao_encontrada`, `item_nao_encontrado` |
| `409` | E-mail já cadastrado, estado incompatível ou chave de acesso corrigida que já é de outra nota da conta | `conta_existente`, `estado_invalido`, `nota_repetida` |
| `415` | Arquivo que não é JPEG, PNG nem WebP | `tipo_nao_aceito` |
| `422` | Dados inválidos na confirmação (campo obrigatório, quantidade zero, unidade fora da lista, `item_id` de outra nota ou repetido), imagem corrompida ou nota ilegível (por exemplo, data ou unidade sem leitura válida) | `dados_invalidos`, `imagem_invalida`, `nota_ilegivel` |
| `501` | Rota ainda sem implementação (fora do modo mock) | `nao_implementado` |

## Decisões

- **Uma chamada para ler e gravar o rascunho** (`POST /notas` em multipart). O app faz uma chamada só, e a regra de duplicata fica na API, que os agentes também usam.
- **Unidades fixas** (`UN`, `KG`, `G`, `L`, `ML`, `PCT`, `CX`), as mesmas do OCR; quantidade sempre maior que zero.
- **Chat síncrono e em JSON**, sem streaming. Uma foto de nota vai em `imagem_base64`; o agente de Inventário a lê com os mesmos serviços do `POST /notas` e a resposta traz `rascunho_nota_id` para o app abrir a revisão (S3-01, ver [`agentes.md`](agentes.md#leitura-de-nota-e-porteiro-s3-01)). O campo `nota_id` do pedido não é usado.
- **Contas próprias** (D14): cadastro e login por e-mail/senha na API; hash Argon2id no banco; JWT HS256 com uma hora de validade. Expo SecureStore guarda o token no dispositivo. Sem verificação ou recuperação por e-mail nesta etapa.
- **Isolamento por proprietário**: todas as rotas de dados usam o UUID do JWT; o cliente não envia `usuario_id`. IDs de outra conta respondem `404`, sem revelar a existência do registro.
- **Perfil prático e nutrição**: o chat recebe o `perfil`. Cada receita citada traz descrição, ingredientes disponíveis e faltantes com quantidades, número de porções, tempo e modo de preparo com medidas. `valores_nutricionais` é por porção e inclui a indicação `estimada`.

## Como o app usa

O app pode gerar tipos TypeScript direto do contrato:

```bash
npx openapi-typescript src/api/openapi.json -o src/app/api.d.ts
```

## Mudar o contrato

O arquivo `openapi.json` tem um teste que falha se ele estiver desatualizado. Depois de mudar um modelo ou uma rota:

```bash
cd src/api && python -m app.exportar_openapi
```

e comite o arquivo junto. Mudança que quebra o contrato (campo removido ou renomeado) exige avisar o app (Matheus, por ora) e os agentes (Pedro) **antes** do merge.

## Verificação

Os testes conferem: cada exemplo valida contra o próprio modelo; o `openapi.json` está em dia; cada rota responde em modo mock com o status do contrato; sem `MOCK` a rota responde `501` no formato de erro; arquivo que não é imagem dá `415`; quantidade zero, unidade inválida e perfil inválido dão `422`. A API também foi subida de verdade em modo mock e respondeu a `GET /despensa` e `POST /notas` com a foto.

Os testes com PostgreSQL verificam cadastro/login, senha incorreta, token ausente/expirado,
isolamento entre duas contas para despensa e perfil, IDs de outra conta e reenvio da
mesma nota em contas diferentes.

## Limitações

- O mock devolve sempre o mesmo exemplo; ele não guarda estado (adicionar um item não o faz aparecer em `GET /despensa`).
- O contrato ainda não foi revisado pelo app e pelos agentes (critério da S1-04).
- A autenticação própria não tem verificação/recuperação de senha nem limitação de tentativas nesta etapa. Antes de expor a API, use HTTPS; não transmita senha ou token por HTTP.
