# API: esquema do banco (S1-04)

O banco é um único PostgreSQL 16 com pgvector ([`banco-de-dados.md`](banco-de-dados.md)). Este documento descreve as tabelas da despensa e das notas; a tabela `receitas` e seus índices vêm do trabalho de receitas ([`receitas.md`](receitas.md)).

## Diagrama

```mermaid
erDiagram
    notas ||--o{ itens_nota : "tem"
    notas ||--o{ correcoes : "registra"
    itens_nota ||--o{ correcoes : "sofre"
    itens_nota ||--o{ itens_despensa : "origina"

    notas {
        bigint id PK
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
        text descricao "como impressa"
        numeric quantidade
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
        text nome
        text nome_tbca "chave para cruzar com receitas"
        numeric quantidade
        text unidade
        date validade
        text origem "nota, manual ou chat"
        bigint item_nota_id FK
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

## Como o fluxo da nota usa as tabelas

1. A foto chega, o OCR devolve o JSON e o serviço grava uma **nota em `rascunho`** com seus `itens_nota`. Nada vai para a despensa ainda.
2. O usuário revisa item por item. Cada mudança vira uma linha em `correcoes` com o valor lido e o valor final. Essa tabela alimenta a DAG `qualidade_ocr`.
3. Ao **confirmar**, a nota passa a `confirmada` e os itens finais entram em `itens_despensa` (`origem = 'nota'`). Se o usuário **descartar**, a nota passa a `descartada`.

`itens_nota` guarda o que o OCR leu; o que o usuário mudou fica em `correcoes`. Item que o OCR esqueceu e o usuário adicionou é uma linha de `itens_nota` com `origem = 'usuario'` e uma correção `adicionado`. Item que o usuário apagou gera a correção `removido`.

## Nota repetida

Uma nota não pode ser enviada duas vezes. O serviço usa três sinais, e o banco garante os dois primeiros:

| Sinal | Garantia | Observação |
|---|---|---|
| `chave_acesso` igual | índice único | O OCR acerta a chave em cerca de 25% das notas, então ela sozinha não basta |
| `hash_imagem` igual | índice único | Só pega a mesma foto, não outra foto da mesma nota |
| `data` e `impressao_itens` iguais | índice de apoio; o serviço decide | A impressão é um resumo das descrições e quantidades, na ordem normalizada |

Os índices únicos ignoram notas `descartadas`: quem descartou um rascunho pode enviar a foto de novo. Se o serviço achar uma repetida, não cria rascunho novo: devolve `repetida = true` e o id da nota existente (S2-07).

## Decisões

- **Sem preços, total, mercado nem CNPJ** (D18): o OCR não os devolve, então o banco não os guarda (minimização de dados, LGPD).
- **Usuário único no MVP** (D14): não há tabela de usuários nem login. É uma limitação registrada: dois aparelhos veem a mesma despensa.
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

Banco novo, do zero: as extensões vêm do `01-extensoes.sql` do Compose, depois `python -m receitas.esquema` (em `src/rag`) e `python -m app.migracoes`. A ordem entre os dois não importa, porque não há chave estrangeira entre eles.

## Verificação

Os testes sobem o esquema num Postgres real (`TEST_DATABASE_URL`, também no CI) e conferem: criação do zero, não reaplicar, repetida por hash e por chave, descartada pode reenviar, chave inválida, status e unidade inválidos, quantidade positiva e o que acontece ao apagar uma nota. Verificado também com as tabelas de receitas do mesmo banco.

## Limitações

- A nota repetida pelo conjunto de itens pode dar falso positivo: duas compras iguais no mesmo dia (raro) seriam tratadas como a mesma.
- Sem tabela de conversas: o estado do chat fica por conta dos agentes e será definido na S2-14.
