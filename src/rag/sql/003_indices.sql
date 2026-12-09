CREATE EXTENSION IF NOT EXISTS pg_trgm;

ALTER TABLE receitas
    ADD COLUMN IF NOT EXISTS tsv tsvector GENERATED ALWAYS AS (
        setweight(to_tsvector('english', titulo), 'A')
        || setweight(to_tsvector('english', ner_texto), 'B')
    ) STORED;

CREATE INDEX IF NOT EXISTS receitas_tsv_idx
    ON receitas USING gin (tsv);

CREATE INDEX IF NOT EXISTS receitas_titulo_trgm_idx
    ON receitas USING gin (titulo gin_trgm_ops);

CREATE INDEX IF NOT EXISTS receitas_embedding_idx
    ON receitas USING hnsw (embedding vector_cosine_ops);
