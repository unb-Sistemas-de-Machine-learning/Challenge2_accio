import psycopg
import pytest

from receitas.esquema import aplicar_esquema

INSERIR = """
    INSERT INTO receitas
        (hash, uid_origem, fonte, titulo, ingredientes_texto, ner_texto, instrucoes)
    VALUES (%s, 'u1', 'teste', %s, '1.0 egg', 'egg', 'boil the egg')
"""
HASH = "a" * 64


def contar(conexao):
    return conexao.execute("SELECT count(*) FROM receitas").fetchone()[0]


def test_esquema_e_criado_em_banco_vazio(conexao):
    assert "001_receitas.sql" in aplicar_esquema(conexao)
    assert contar(conexao) == 0


def test_reaplicar_o_esquema_mantem_os_dados(conexao):
    aplicar_esquema(conexao)
    conexao.execute(INSERIR, (HASH, "boiled egg"))

    aplicar_esquema(conexao)

    assert contar(conexao) == 1


def test_hash_repetido_e_recusado(conexao):
    aplicar_esquema(conexao)
    conexao.execute(INSERIR, (HASH, "boiled egg"))

    with pytest.raises(psycopg.errors.UniqueViolation):
        conexao.execute(INSERIR, (HASH, "outro titulo"))


@pytest.mark.parametrize(("hash_", "titulo"), [(HASH, "   "), ("curto", "egg")])
def test_dados_invalidos_sao_recusados(conexao, hash_, titulo):
    aplicar_esquema(conexao)

    with pytest.raises(psycopg.errors.CheckViolation):
        conexao.execute(INSERIR, (hash_, titulo))
