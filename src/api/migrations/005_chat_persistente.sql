CREATE TABLE conversas_chat (
    id TEXT PRIMARY KEY,
    usuario_id UUID NOT NULL UNIQUE REFERENCES usuarios (id) ON DELETE CASCADE,
    criada_em TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE mensagens_chat (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    conversa_id TEXT NOT NULL REFERENCES conversas_chat (id) ON DELETE CASCADE,
    autor TEXT NOT NULL CHECK (autor IN ('voce', 'assistente')),
    texto TEXT NOT NULL,
    receitas JSONB NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(receitas) = 'array'),
    mostrar_nutricao BOOLEAN NOT NULL DEFAULT FALSE,
    criada_em TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX mensagens_chat_conversa_id_idx
    ON mensagens_chat (conversa_id, id);
