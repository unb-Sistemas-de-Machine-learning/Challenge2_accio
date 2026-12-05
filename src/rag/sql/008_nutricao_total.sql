ALTER TABLE receitas
    ADD COLUMN IF NOT EXISTS nutricao_total JSONB;
