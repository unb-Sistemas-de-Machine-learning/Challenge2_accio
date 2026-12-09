CREATE TABLE IF NOT EXISTS receitas (
    id                 BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    hash               TEXT NOT NULL UNIQUE CHECK (hash ~ '^[0-9a-f]{64}$'),
    uid_origem         TEXT NOT NULL,
    fonte              TEXT NOT NULL,
    link               TEXT,
    titulo             TEXT NOT NULL CHECK (btrim(titulo) <> ''),
    descricao          TEXT,
    ingredientes_texto TEXT NOT NULL CHECK (btrim(ingredientes_texto) <> ''),
    ner_texto          TEXT NOT NULL,
    instrucoes         TEXT NOT NULL CHECK (btrim(instrucoes) <> ''),
    carregado_em       TIMESTAMPTZ NOT NULL DEFAULT now()
);
