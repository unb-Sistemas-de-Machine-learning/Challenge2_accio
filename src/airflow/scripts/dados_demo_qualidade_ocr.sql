-- Dados inventados para demonstrar a DAG qualidade_ocr. Nunca use notas reais aqui.
-- Cria 6 notas confirmadas ontem (5 itens lidos pelo OCR em cada) e apaga antes os dados
-- de demonstração anteriores (marcados com "demo" no json_ocr). Rode com o usuário da aplicação:
--   cenário abaixo do limite (7 de 30 itens corrigidos, 23,3%): -v cenario=abaixo
--   cenário acima do limite (13 de 30 itens corrigidos, 43,3%): -v cenario=acima
\set ON_ERROR_STOP on

BEGIN;

DELETE FROM notas WHERE json_ocr ->> 'demo' = 'true';

CREATE TEMP TABLE demo_parametros ON COMMIT DROP AS
SELECT
    date_trunc('day', now()) - interval '1 day' AS ontem,
    CASE :'cenario' WHEN 'abaixo' THEN 3 WHEN 'acima' THEN 6 END AS notas_com_erro,
    '00000000-0000-0000-0000-000000000001'::uuid AS usuario;

DO $$
BEGIN
    IF (SELECT notas_com_erro FROM demo_parametros) IS NULL THEN
        RAISE EXCEPTION 'Use -v cenario=abaixo ou -v cenario=acima';
    END IF;
END $$;

INSERT INTO notas (usuario_id, status, data, chave_acesso, hash_imagem, impressao_itens, json_ocr, criado_em, confirmado_em)
SELECT
    usuario,
    'confirmada',
    ontem::date,
    CASE WHEN n = 3 THEN NULL ELSE lpad('9' || n, 44, '0') END,
    encode(sha256(('demo-' || n)::bytea), 'hex'),
    'demo-itens-' || n,
    '{"demo": true}',
    ontem + make_interval(hours => 8 + n),
    ontem + make_interval(hours => 8 + n, mins => 5)
FROM demo_parametros, generate_series(1, 6) AS n;

INSERT INTO notas (usuario_id, status, data, hash_imagem, impressao_itens, json_ocr, criado_em)
SELECT usuario, 'rascunho', ontem::date, encode(sha256('demo-rascunho'::bytea), 'hex'), 'demo-itens-4',
       '{"demo": true}', ontem - interval '2 days'
FROM demo_parametros;

INSERT INTO itens_nota (nota_id, ordem, descricao, quantidade, unidade)
SELECT nota.id, ordem, 'ITEM DEMO ' || ordem, 1, 'UN'
FROM notas nota, generate_series(1, 5) AS ordem
WHERE nota.json_ocr ->> 'demo' = 'true' AND nota.status = 'confirmada';

INSERT INTO correcoes (nota_id, item_nota_id, campo, valor_ocr, valor_usuario)
SELECT item.nota_id, item.id, 'descricao', item.descricao, 'ITEM CORRIGIDO ' || item.ordem
FROM itens_nota item
JOIN notas nota ON nota.id = item.nota_id
WHERE nota.json_ocr ->> 'demo' = 'true'
  AND item.ordem <= 2
  AND nota.impressao_itens IN (
      SELECT 'demo-itens-' || n FROM demo_parametros, generate_series(1, notas_com_erro) AS n
  );

INSERT INTO correcoes (nota_id, item_nota_id, campo, valor_ocr, valor_usuario)
SELECT item.nota_id, item.id, 'removido', item.descricao, NULL
FROM itens_nota item
JOIN notas nota ON nota.id = item.nota_id
WHERE nota.impressao_itens = 'demo-itens-1' AND nota.json_ocr ->> 'demo' = 'true' AND item.ordem = 5;

WITH adicionado AS (
    INSERT INTO itens_nota (nota_id, ordem, origem, descricao, quantidade, unidade)
    SELECT id, 6, 'usuario', 'ITEM QUE O OCR NAO LEU', 1, 'UN'
    FROM notas WHERE impressao_itens = 'demo-itens-2' AND json_ocr ->> 'demo' = 'true'
    RETURNING id, nota_id, descricao
)
INSERT INTO correcoes (nota_id, item_nota_id, campo, valor_ocr, valor_usuario)
SELECT nota_id, id, 'adicionado', NULL, descricao FROM adicionado;

COMMIT;

SELECT :'cenario' AS cenario,
       count(*) FILTER (WHERE status = 'confirmada') AS notas_confirmadas,
       count(*) FILTER (WHERE status = 'rascunho') AS rascunhos
FROM notas WHERE json_ocr ->> 'demo' = 'true';
