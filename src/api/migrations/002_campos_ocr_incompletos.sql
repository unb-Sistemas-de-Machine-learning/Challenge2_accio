    ALTER TABLE itens_nota
    ALTER COLUMN descricao DROP NOT NULL,
    ALTER COLUMN quantidade DROP NOT NULL;

ALTER TABLE itens_nota
    DROP CONSTRAINT IF EXISTS itens_nota_descricao_check,
    DROP CONSTRAINT IF EXISTS itens_nota_quantidade_check;
