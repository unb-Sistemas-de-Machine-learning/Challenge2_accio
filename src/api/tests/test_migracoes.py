import json
from shutil import copyfile
from uuid import UUID

import psycopg
import pytest

from app.migracoes import PASTA_DE_MIGRACOES, TABELA_DE_CONTROLE, aplicar_migracoes

HASH_A = "a" * 64
HASH_B = "b" * 64
CHAVE = "3" * 44
USUARIO_LEGADO = UUID("00000000-0000-0000-0000-000000000001")


def _inserir_nota(conexao, hash_imagem=HASH_A, chave=None, status="rascunho"):
    return conexao.execute(
        """
        INSERT INTO notas
            (usuario_id, hash_imagem, chave_acesso, impressao_itens, json_ocr, status)
        VALUES (%s, %s, %s, 'x', %s, %s) RETURNING id
        """,
        (USUARIO_LEGADO, hash_imagem, chave, json.dumps({"itens": []}), status),
    ).fetchone()[0]


def test_aplica_as_migracoes_do_zero_e_cria_as_tabelas(conexao):
    aplicadas = aplicar_migracoes(conexao)

    assert aplicadas == [a.name for a in sorted(PASTA_DE_MIGRACOES.glob("*.sql"))]
    tabelas = {
        linha[0]
        for linha in conexao.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = current_schema()"
        ).fetchall()
    }
    assert {
        "notas",
        "itens_nota",
        "correcoes",
        "itens_despensa",
        TABELA_DE_CONTROLE,
    } <= tabelas


def test_rodar_de_novo_nao_reaplica(conexao):
    aplicar_migracoes(conexao)

    assert aplicar_migracoes(conexao) == []


def test_migracao_de_contas_preserva_despensa_e_notas_existentes(conexao, tmp_path):
    migracoes_anteriores = sorted(PASTA_DE_MIGRACOES.glob("*.sql"))[:2]
    for arquivo in migracoes_anteriores:
        copyfile(arquivo, tmp_path / arquivo.name)
    aplicar_migracoes(conexao, tmp_path)

    nota_id = conexao.execute(
        """
        INSERT INTO notas (hash_imagem, impressao_itens, json_ocr)
        VALUES (%s, 'leite', %s) RETURNING id
        """,
        (HASH_A, json.dumps({"itens": []})),
    ).fetchone()[0]
    conexao.execute(
        """
        INSERT INTO itens_despensa (nome, quantidade, unidade, origem)
        VALUES ('leite', 1, 'UN', 'manual')
        """
    )

    assert aplicar_migracoes(conexao) == [
        arquivo.name for arquivo in sorted(PASTA_DE_MIGRACOES.glob("*.sql"))[2:]
    ]
    assert (
        conexao.execute(
            "SELECT usuario_id FROM notas WHERE id = %s", (nota_id,)
        ).fetchone()[0]
        == USUARIO_LEGADO
    )
    assert (
        conexao.execute(
            "SELECT usuario_id FROM itens_despensa WHERE nome = 'leite'"
        ).fetchone()[0]
        == USUARIO_LEGADO
    )


def test_nota_repetida_pelo_hash_da_imagem_e_recusada(conexao):
    aplicar_migracoes(conexao)
    _inserir_nota(conexao)

    with pytest.raises(psycopg.errors.UniqueViolation):
        _inserir_nota(conexao)


def test_nota_repetida_pela_chave_de_acesso_e_recusada(conexao):
    aplicar_migracoes(conexao)
    _inserir_nota(conexao, HASH_A, CHAVE)

    with pytest.raises(psycopg.errors.UniqueViolation):
        _inserir_nota(conexao, HASH_B, CHAVE)


def test_nota_descartada_pode_ser_enviada_de_novo(conexao):
    aplicar_migracoes(conexao)
    _inserir_nota(conexao, HASH_A, CHAVE, status="descartada")

    assert _inserir_nota(conexao, HASH_A, CHAVE)


def test_chave_de_acesso_invalida_e_recusada(conexao):
    aplicar_migracoes(conexao)

    with pytest.raises(psycopg.errors.CheckViolation):
        _inserir_nota(conexao, chave="123")


def test_status_e_unidade_invalidos_sao_recusados(conexao):
    aplicar_migracoes(conexao)

    with pytest.raises(psycopg.errors.CheckViolation):
        _inserir_nota(conexao, status="pendente")
    with pytest.raises(psycopg.errors.CheckViolation):
        conexao.execute(
            "INSERT INTO itens_despensa "
            "(usuario_id, nome, quantidade, unidade, origem) "
            "VALUES (%s, 'arroz', 1, 'SACO', 'manual')",
            (USUARIO_LEGADO,),
        )


def test_item_da_despensa_exige_quantidade_positiva(conexao):
    aplicar_migracoes(conexao)

    with pytest.raises(psycopg.errors.CheckViolation):
        conexao.execute(
            "INSERT INTO itens_despensa "
            "(usuario_id, nome, quantidade, unidade, origem) "
            "VALUES (%s, 'arroz', 0, 'KG', 'manual')",
            (USUARIO_LEGADO,),
        )


def test_item_de_nota_aceita_nome_e_quantidade_ausentes_no_rascunho(conexao):
    aplicar_migracoes(conexao)
    nota_id = _inserir_nota(conexao)

    conexao.execute(
        """
        INSERT INTO itens_nota (nota_id, ordem, descricao, quantidade, unidade)
        VALUES (%s, 1, NULL, NULL, 'UN')
        """,
        (nota_id,),
    )

    assert conexao.execute(
        "SELECT descricao, quantidade FROM itens_nota WHERE nota_id = %s",
        (nota_id,),
    ).fetchone() == (None, None)


def test_apagar_a_nota_apaga_itens_e_correcoes_mas_mantem_a_despensa(conexao):
    aplicar_migracoes(conexao)
    nota = _inserir_nota(conexao)
    item = conexao.execute(
        "INSERT INTO itens_nota (nota_id, ordem, descricao, quantidade, unidade) "
        "VALUES (%s, 1, 'LEITE INT 1L', 2, 'UN') RETURNING id",
        (nota,),
    ).fetchone()[0]
    conexao.execute(
        "INSERT INTO correcoes (nota_id, item_nota_id, campo, valor_ocr, valor_usuario) "
        "VALUES (%s, %s, 'descricao', 'LEITE INT 1I', 'LEITE INT 1L')",
        (nota, item),
    )
    conexao.execute(
        """
        INSERT INTO itens_despensa
            (usuario_id, nome, quantidade, unidade, origem, item_nota_id)
        VALUES (%s, 'leite integral', 2, 'UN', 'nota', %s)
        """,
        (USUARIO_LEGADO, item),
    )

    conexao.execute("DELETE FROM notas WHERE id = %s", (nota,))

    contagens = [
        conexao.execute(f"SELECT count(*) FROM {tabela}").fetchone()[0]
        for tabela in ("itens_nota", "correcoes", "itens_despensa")
    ]
    assert contagens == [0, 0, 1]
    assert (
        conexao.execute("SELECT item_nota_id FROM itens_despensa").fetchone()[0] is None
    )
