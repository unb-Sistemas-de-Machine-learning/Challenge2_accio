# API: esquema do banco (S1-04)

O banco é um único PostgreSQL 16 com pgvector ([`banco-de-dados.md`](banco-de-dados.md)). Este documento descreve as tabelas da despensa, das notas, do histórico de receitas e do Chat; a tabela `receitas` e seus índices vêm do trabalho de receitas ([`receitas.md`](receitas.md)).

## Diagrama

```mermaid
erDiagram
    usuarios ||--o| perfis_usuario : "configura"
    usuarios ||--o{ notas : "envia"
    usuarios ||--o{ itens_despensa : "possui"
    usuarios ||--o{ receitas_usadas : "inicia"
    usuarios ||--o| conversas_chat : "mantém"
    conversas_chat ||--o{ mensagens_chat : "contém"
    notas ||--o{ itens_nota : "tem"
    notas ||--o{ correcoes : "registra"
    itens_nota ||--o{ correcoes : "sofre"
    itens_nota ||--o{ itens_despensa : "origina"

    usuarios {
        uuid id PK
        text email UK
        text senha_hash
        boolean ativo
        timestamptz criado_em
    }
    perfis_usuario {
        uuid usuario_id PK, FK
        text perfil "pratico ou nutricao"
        jsonb aversoes_alergias
        jsonb preferencias
        timestamptz atualizado_em
    }
    notas {
        bigint id PK
        uuid usuario_id FK
        text status "rascunho, confirmada ou descartada"
        date data
        text chave_acesso "44 dígitos, opcional"
        text hash_imagem "sha256 da foto"
        text impressao_itens "impressão digital dos itens"
        jsonb json_ocr "saída bruta do OCR"
        timestamptz criado_em
        timestamptz confirmado_em
    }
    itens_nota {
        bigint id PK
        bigint nota_id FK
        int ordem
        text origem "ocr ou usuario"
        text descricao "como impressa; NULL se o OCR não leu"
        numeric quantidade "NULL se o OCR não leu"
        text unidade
        boolean alimento "decidido pelo porteiro"
    }
    correcoes {
        bigint id PK
        bigint nota_id FK
        bigint item_nota_id FK
        text campo
        text valor_ocr
        text valor_usuario
    }
    itens_despensa {
        bigint id PK
        uuid usuario_id FK
        text nome
        text nome_tbca "chave para cruzar com receitas"
        numeric quantidade
        text unidade
        date validade
        text origem "nota, manual ou chat"
        bigint item_nota_id FK
    }
    receitas_usadas {
        bigint id PK
        uuid usuario_id FK
        bigint receita_id
        jsonb receita "snapshot exibido no app"
        boolean mostrar_nutricao
        timestamptz usada_em
        jsonb desconto "resultado da confirmação"
    }
    conversas_chat {
        text id PK
        uuid usuario_id FK, UK
        timestamptz criada_em
    }
    mensagens_chat {
        bigint id PK
        text conversa_id FK
        text autor "voce ou assistente"
        text texto
        jsonb receitas "cartões citados"
        boolean mostrar_nutricao
        timestamptz criada_em
    }
    receitas {
        bigint id PK
        text titulo
        text ingredientes_texto
        vector embedding
        tsvector tsv
    }
```

`receitas` aparece sem ligação porque o cruzamento com a despensa é feito na busca (por `nome_tbca`, D8), não por chave estrangeira.

`receitas_usadas` também não tem chave estrangeira para `receitas`: guarda o snapshot
da receita efetivamente apresentada, mesmo que o catálogo seja atualizado ou a receita
seja removida. A conta é a proprietária do histórico, e o resultado do desconto é
gravado para impedir que a mesma utilização altere a despensa duas vezes.

Cada usuário possui no máximo uma conversa contínua. `mensagens_chat` contém apenas
texto, autor e cartões estruturados de receitas; imagens e conteúdo base64 não são
armazenados. O histórico é separado por usuário pela conversa proprietária e mantém
somente as 20 mensagens mais recentes (10 perguntas e 10 respostas); mensagens mais antigas são removidas.

## Como o fluxo da nota usa as tabelas

1. A foto chega, o OCR devolve os dados que conseguiu ler e o serviço grava uma **nota em `rascunho`** com seus `itens_nota`. Nome ou quantidade não lidos ficam como `NULL`; nada vai para a despensa ainda.
2. No modal da Despensa, o usuário completa nome e quantidade ausentes ou remove itens. Cada mudança vira uma linha em `correcoes` com o valor lido e o valor final. Essa tabela alimenta a DAG `qualidade_ocr`.
3. Ao **confirmar**, a nota passa a `confirmada` e os itens finais entram em `itens_despensa` (`origem = 'nota'`). Se o usuário **descartar**, a nota passa a `descartada`.

`itens_nota` guarda o que o OCR leu; o que o usuário mudou fica em `correcoes`. Campos OCR incompletos permanecem nulos apenas no rascunho; a confirmação exige dados completos para cada item mantido. Item que o OCR esqueceu e o usuário adicionou é uma linha de `itens_nota` com `origem = 'usuario'` e uma correção `adicionado`. Item que o usuário apagou gera a correção `removido`.

## Nota repetida

Uma nota não pode ser enviada duas vezes. O serviço usa três sinais, e o banco garante os dois primeiros:

| Sinal | Garantia | Observação |
|---|---|---|
| `chave_acesso` igual ou quase igual | índice único para a igual; a aproximada é feita pelo serviço | Até **4 dos 44 dígitos** diferentes. O OCR acerta a chave inteira em cerca de 37% das notas e deixa outros 37% sem chave, então ela sozinha não basta |
| `hash_imagem` igual | índice único | Só pega a mesma foto, não outra foto da mesma nota |
| `data` e `impressao_itens` iguais | índice de apoio; o serviço decide | A impressão é o SHA-256 das linhas `DESCRIÇÃO EM MAIÚSCULAS|quantidade|unidade`, com espaços repetidos removidos e as linhas em ordem alfabética. Se algum item estiver incompleto, esse sinal não é usado para evitar falso positivo |

Os índices únicos são escopados por `usuario_id` e ignoram notas `descartadas`: a mesma foto pode existir em contas diferentes, e quem descartou um rascunho pode enviar a foto de novo. O serviço testa os sinais nessa ordem e para no primeiro que acertar. Se achar uma repetida, não cria rascunho novo: devolve `repetida = true` e o id da nota existente (S2-07). Se duas fotos da mesma nota chegarem ao mesmo tempo na mesma conta, o índice único barra a segunda e o serviço a trata como repetida.

### Por que 4 dígitos

Medido nas 250 notas de validação da R6 (sintéticas): 93 saem com a chave exata, 93 sem chave (a leitura vem com tamanho errado e o OCR a descarta) e 64 com 44 dígitos e algum errado. Entre as 64, 20 erram 1 dígito, 9 erram 2, 3 erram 3, 5 erram 4 e as outras 27 erram 5 ou mais (até 29). Com tolerância 4 a chave pega 37 das 64 (58%); com 2, pegaria 29 (45%). O risco de juntar duas notas diferentes é pequeno: duas chaves de verdade diferem no número da nota, no código aleatório e no dígito verificador, em geral em 9 dígitos ou mais.

### O que escapa

Uma segunda foto da mesma nota tem hash diferente, e a leitura costuma errar a chave e alguns itens. Só a chave aproximada (quando existe) e a coincidência exata de data e itens a pegam. Pela medição acima, a chave pega cerca de metade dos reenvios (37% exatas mais 15% aproximadas), e o resto depende de a data e os itens saírem idênticos; a mesma foto reenviada é sempre pega. Isso é uma limitação registrada, e o usuário ainda revisa o rascunho antes de confirmar.

## Decisões

- **Sem preços, total, mercado nem CNPJ** (D18): o OCR não os devolve, então o banco não os guarda (minimização de dados, LGPD).
- **Contas próprias** (D14): cada conta tem e-mail único, senha derivada com Argon2id e perfil separado. A API emite JWT HS256 com validade de uma hora; o app guarda o token no Expo SecureStore e o envia como `Authorization: Bearer`. Não há verificação/recuperação por e-mail nem renovação automática nesta etapa: após uma hora, a pessoa entra de novo.
- **Isolamento no servidor**: despensa, notas, duplicatas e perfil são consultados ou alterados pelo `usuario_id` validado no JWT. IDs de outra conta respondem como inexistentes; o app não escolhe o proprietário enviando um ID no corpo.
- **Dados anteriores à migração 003**: são atribuídos à conta inicial inativa. Uma única execução de `python -m app.preparar_conta_inicial` define o e-mail e a senha dessa conta, preservando a despensa e as notas; novas contas começam vazias.
- **`nome_tbca` pode ser nulo** (D8): a ingestão preenche quando consegue casar o item com a TBCA; sem correspondência, o item entra só com o nome.
- **Unidades fixas** (`UN`, `KG`, `G`, `L`, `ML`, `PCT`, `CX`), as mesmas do OCR, validadas no banco.
- **Quantidade maior que zero**: item que acaba é removido, não fica com zero.
- **Validade opcional**: a nota não traz vencimento; o app sugere um padrão por categoria e o usuário ajusta. É apoio, não garantia de segurança alimentar.

## Migrações

SQL numerado em [`src/api/migrations/`](../src/api/migrations/), aplicado por um script que guarda o que já rodou na tabela `migracoes_aplicadas` (rodar de novo não reaplica nada), no mesmo estilo dos arquivos de receitas.

```bash
cd src/api
DATABASE_URL=postgresql://... python -m app.migracoes
```

A migração `003_contas_e_dados_por_usuario.sql` cria `usuarios` e `perfis_usuario`,
atribui os registros existentes à conta inicial inativa e adiciona o proprietário
às notas e à despensa. Configure `JWT_SECRET_KEY` com pelo menos 32 caracteres no
ambiente da API. Depois da migração, execute uma vez:

```bash
python -m app.preparar_conta_inicial
```

O comando solicita e-mail e senha sem mostrar a senha no terminal. Em Compose,
execute-o com um terminal interativo no serviço `api`.

Banco novo, do zero: as extensões vêm do `01-extensoes.sql` do Compose, depois `python -m receitas.esquema` (em `src/rag`) e `python -m app.migracoes`. A ordem entre os dois não importa, porque não há chave estrangeira entre eles.

A migração `004_ultimas_receitas.sql` cria o histórico por conta, sem chave
estrangeira para o catálogo de receitas; o script acima a aplica junto com as
migrações pendentes.

A migração `005_chat_persistente.sql` cria a conversa única e suas mensagens por
conta. Mensagens de consultas pontuais enviadas com `salvar_historico=false` não
são inseridas nessas tabelas.

## Verificação

Os testes sobem o esquema num Postgres real (`TEST_DATABASE_URL`, também no CI) e conferem, além do fluxo da nota (repetida pelos três sinais, tolerância de 4 e de 5 dígitos, reenvio após descartar, confirmar com cada tipo de correção, 409 ao confirmar duas vezes, chave corrigida que já é de outra nota): criação do zero, não reaplicar, repetida por hash e por chave, descartada pode reenviar, chave inválida, status e unidade inválidos, quantidade positiva e o que acontece ao apagar uma nota. Verificado também com as tabelas de receitas do mesmo banco.

## Limitações

- A nota repetida pelo conjunto de itens pode dar falso positivo: duas compras iguais no mesmo dia (raro) seriam tratadas como a mesma.
- O login próprio ainda não oferece confirmação ou recuperação de senha, limitação de tentativas nem refresh token. A validade do token é de uma hora; o usuário precisa autenticar novamente ao expirar.
- Item com unidade ou quantidade que o OCR devolve fora das regras (unidade fora das sete, quantidade zero, ou que o banco não guarda, abaixo de 0,001 ou acima de 9.999.999) faz a nota inteira ser recusada com `nota_ilegivel` e nada é gravado. Na R6, 7 das 250 notas de validação não geraram nota válida (por qualquer motivo, não só por unidade ou quantidade).
- Confirmar uma nota não junta o item com outro igual que já esteja na despensa: duas compras de leite viram duas linhas. `nome_tbca` e `alimento` ficam vazios até a normalização (D8) e o porteiro (S3-01).
- O transcript do Chat fica no PostgreSQL por conta. O estado/checkpoint do LangGraph permanece em `MemorySaver`: após reiniciar a API, as mensagens continuam visíveis, mas o agente não recupera o contexto antigo.
