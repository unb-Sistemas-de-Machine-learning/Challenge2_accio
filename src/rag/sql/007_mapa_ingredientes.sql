ALTER TABLE alimentos_nutricao
    ADD COLUMN IF NOT EXISTS nutrientes_estimados BOOLEAN NOT NULL DEFAULT false;

CREATE TABLE IF NOT EXISTS mapa_ingredientes (
    nome TEXT PRIMARY KEY,
    alimento_id INTEGER REFERENCES alimentos_nutricao (id),
    gramas_por_xicara NUMERIC CHECK (gramas_por_xicara > 0),
    gramas_por_unidade NUMERIC CHECK (gramas_por_unidade > 0),
    kcal NUMERIC,
    proteina_g NUMERIC,
    gordura_g NUMERIC,
    carboidrato_g NUMERIC,
    acucar_g NUMERIC,
    modelo TEXT NOT NULL,
    mapeado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);
