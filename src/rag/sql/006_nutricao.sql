CREATE TABLE IF NOT EXISTS alimentos_nutricao (
    id INTEGER PRIMARY KEY,
    nome TEXT NOT NULL,
    categoria TEXT NOT NULL,
    kcal NUMERIC,
    proteina_g NUMERIC,
    gordura_g NUMERIC,
    carboidrato_g NUMERIC,
    acucar_g NUMERIC
);
