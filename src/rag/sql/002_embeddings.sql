CREATE EXTENSION IF NOT EXISTS vector;

ALTER TABLE receitas
    ADD COLUMN IF NOT EXISTS embedding vector(384),
    ADD COLUMN IF NOT EXISTS embedding_assinatura TEXT;
