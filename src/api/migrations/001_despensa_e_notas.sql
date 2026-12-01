CREATE TABLE notas (
    id               BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    status           TEXT NOT NULL DEFAULT 'rascunho'
                     CHECK (status IN ('rascunho', 'confirmada', 'descartada')),
    data             DATE,
    chave_acesso     TEXT CHECK (chave_acesso ~ '^[0-9]{44}$'),
    hash_imagem      TEXT NOT NULL CHECK (hash_imagem ~ '^[0-9a-f]{64}$'),
    impressao_itens  TEXT NOT NULL,
    json_ocr         JSONB NOT NULL,
    criado_em        TIMESTAMPTZ NOT NULL DEFAULT now(),
    confirmado_em    TIMESTAMPTZ
);

CREATE UNIQUE INDEX notas_chave_acesso_ativa_idx
    ON notas (chave_acesso)
    WHERE chave_acesso IS NOT NULL AND status <> 'descartada';

CREATE UNIQUE INDEX notas_hash_imagem_ativa_idx
    ON notas (hash_imagem)
    WHERE status <> 'descartada';

CREATE INDEX notas_data_impressao_idx
    ON notas (data, impressao_itens)
    WHERE status <> 'descartada';

CREATE TABLE itens_nota (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nota_id     BIGINT NOT NULL REFERENCES notas (id) ON DELETE CASCADE,
    ordem       INTEGER NOT NULL CHECK (ordem >= 1),
    origem      TEXT NOT NULL DEFAULT 'ocr' CHECK (origem IN ('ocr', 'usuario')),
    descricao   TEXT NOT NULL CHECK (btrim(descricao) <> ''),
    quantidade  NUMERIC(10, 3) NOT NULL CHECK (quantidade > 0),
    unidade     TEXT NOT NULL CHECK (unidade IN ('UN', 'KG', 'G', 'L', 'ML', 'PCT', 'CX')),
    alimento    BOOLEAN,
    UNIQUE (nota_id, ordem)
);

CREATE TABLE correcoes (
    id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nota_id        BIGINT NOT NULL REFERENCES notas (id) ON DELETE CASCADE,
    item_nota_id   BIGINT REFERENCES itens_nota (id) ON DELETE CASCADE,
    campo          TEXT NOT NULL CHECK (campo IN (
                       'data', 'chave_acesso', 'descricao', 'quantidade',
                       'unidade', 'removido', 'adicionado'
                   )),
    valor_ocr      TEXT,
    valor_usuario  TEXT,
    criado_em      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX correcoes_nota_idx ON correcoes (nota_id);

CREATE TABLE itens_despensa (
    id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome           TEXT NOT NULL CHECK (btrim(nome) <> ''),
    nome_tbca      TEXT,
    quantidade     NUMERIC(10, 3) NOT NULL CHECK (quantidade > 0),
    unidade        TEXT NOT NULL CHECK (unidade IN ('UN', 'KG', 'G', 'L', 'ML', 'PCT', 'CX')),
    validade       DATE,
    origem         TEXT NOT NULL CHECK (origem IN ('nota', 'manual', 'chat')),
    item_nota_id   BIGINT REFERENCES itens_nota (id) ON DELETE SET NULL,
    criado_em      TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_em  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX itens_despensa_validade_idx
    ON itens_despensa (validade)
    WHERE validade IS NOT NULL;

CREATE INDEX itens_despensa_nome_trgm_idx
    ON itens_despensa USING gin (nome gin_trgm_ops);
