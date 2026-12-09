CREATE TABLE receitas_usadas (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuario_id UUID NOT NULL REFERENCES usuarios (id) ON DELETE CASCADE,
    receita_id BIGINT NOT NULL,
    receita JSONB NOT NULL,
    mostrar_nutricao BOOLEAN NOT NULL DEFAULT FALSE,
    usada_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    desconto JSONB,
    CHECK ((desconto IS NULL) OR jsonb_typeof(desconto) = 'object')
);

CREATE INDEX receitas_usadas_usuario_recencia_idx
    ON receitas_usadas (usuario_id, usada_em DESC, id DESC);
