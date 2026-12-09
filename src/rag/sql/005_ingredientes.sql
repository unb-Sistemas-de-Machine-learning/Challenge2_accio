ALTER TABLE receitas
    ADD COLUMN IF NOT EXISTS ingredientes JSONB,
    ADD COLUMN IF NOT EXISTS porcoes INTEGER CHECK (porcoes > 0),
    ADD COLUMN IF NOT EXISTS enriquecido_em TIMESTAMPTZ;

CREATE INDEX IF NOT EXISTS receitas_pendentes_de_enriquecimento_idx
    ON receitas (id) WHERE enriquecido_em IS NULL;
