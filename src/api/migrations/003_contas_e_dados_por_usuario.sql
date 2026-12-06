CREATE TABLE usuarios (
    id             UUID PRIMARY KEY,
    email          TEXT NOT NULL UNIQUE,
    senha_hash     TEXT,
    ativo          BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK ((ativo AND senha_hash IS NOT NULL) OR (NOT ativo AND senha_hash IS NULL))
);

INSERT INTO usuarios (id, email, senha_hash, ativo)
VALUES (
    '00000000-0000-0000-0000-000000000001',
    'conta-inicial@invalid.local',
    NULL,
    FALSE
);

ALTER TABLE notas ADD COLUMN usuario_id UUID REFERENCES usuarios (id);
ALTER TABLE itens_despensa ADD COLUMN usuario_id UUID REFERENCES usuarios (id);

UPDATE notas
SET usuario_id = '00000000-0000-0000-0000-000000000001';

UPDATE itens_despensa
SET usuario_id = '00000000-0000-0000-0000-000000000001';

ALTER TABLE notas ALTER COLUMN usuario_id SET NOT NULL;
ALTER TABLE itens_despensa ALTER COLUMN usuario_id SET NOT NULL;

DROP INDEX notas_chave_acesso_ativa_idx;
DROP INDEX notas_hash_imagem_ativa_idx;
DROP INDEX notas_data_impressao_idx;

CREATE UNIQUE INDEX notas_chave_acesso_ativa_idx
    ON notas (usuario_id, chave_acesso)
    WHERE chave_acesso IS NOT NULL AND status <> 'descartada';

CREATE UNIQUE INDEX notas_hash_imagem_ativa_idx
    ON notas (usuario_id, hash_imagem)
    WHERE status <> 'descartada';

CREATE INDEX notas_data_impressao_idx
    ON notas (usuario_id, data, impressao_itens)
    WHERE status <> 'descartada';

CREATE INDEX notas_usuario_idx ON notas (usuario_id);
CREATE INDEX itens_despensa_usuario_idx ON itens_despensa (usuario_id);

CREATE TABLE perfis_usuario (
    usuario_id       UUID PRIMARY KEY REFERENCES usuarios (id) ON DELETE CASCADE,
    perfil           TEXT NOT NULL DEFAULT 'pratico'
                     CHECK (perfil IN ('pratico', 'nutricao')),
    aversoes_alergias JSONB NOT NULL DEFAULT '[]'::jsonb
                       CHECK (jsonb_typeof(aversoes_alergias) = 'array'),
    preferencias     JSONB NOT NULL DEFAULT '[]'::jsonb
                     CHECK (jsonb_typeof(preferencias) = 'array'),
    atualizado_em    TIMESTAMPTZ NOT NULL DEFAULT now()
);
