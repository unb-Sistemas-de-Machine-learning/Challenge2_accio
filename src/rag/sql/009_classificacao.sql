CREATE TABLE IF NOT EXISTS classificacao_receitas (
    hash TEXT PRIMARY KEY CHECK (hash ~ '^[0-9a-f]{64}$'),
    culinaria TEXT,
    categoria TEXT,
    tempo_min INTEGER CHECK (tempo_min > 0),
    porcoes INTEGER CHECK (porcoes > 0),
    modelo TEXT NOT NULL,
    classificado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);
