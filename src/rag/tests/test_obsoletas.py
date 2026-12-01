import pytest

from receitas.carga import carregar
from receitas.esquema import aplicar_esquema
from receitas.obsoletas import (
    FORA_DO_ARQUIVO,
    apagar_obsoletas,
    classificar_arquivo,
    listar_obsoletas,
)


def linha(nome, **campos):
    return {
        "uid": nome,
        "name": nome,
        "description": "",
        "link": "",
        "ner": "egg",
        "ingredients": "1.0 egg",
        "steps": "boil the egg .",
    } | campos


def titulos(conexao):
    consulta = "SELECT titulo FROM receitas ORDER BY titulo"
    return [titulo for (titulo,) in conexao.execute(consulta)]


@pytest.fixture
def banco(conexao):
    aplicar_esquema(conexao)
    carregar(conexao, [linha("a"), linha("b"), linha("c")])
    return conexao


ARQUIVO_NOVO = [linha("a"), linha("b", steps="read up on http //bit.ly/x")]


@pytest.mark.parametrize("linhas", [[], [linha("a", ingredients="none none")]])
def test_recusa_arquivo_sem_receita_valida(linhas):
    with pytest.raises(ValueError, match="nenhuma receita válida"):
        classificar_arquivo(linhas)


def test_banco_em_dia_nao_tem_obsoletas(banco):
    assert listar_obsoletas(banco, [linha("a"), linha("b"), linha("c")]) == []


def test_lista_com_o_motivo_sem_apagar(banco):
    obsoletas = listar_obsoletas(banco, ARQUIVO_NOVO)

    assert [(o.titulo, o.motivo) for o in obsoletas] == [
        ("b", "sem_preparo"),
        ("c", FORA_DO_ARQUIVO),
    ]
    assert titulos(banco) == ["a", "b", "c"]


def test_ignora_receitas_de_outra_fonte(banco):
    banco.execute("UPDATE receitas SET fonte = 'outra' WHERE titulo = 'c'")

    assert [o.titulo for o in listar_obsoletas(banco, ARQUIVO_NOVO)] == ["b"]


@pytest.mark.parametrize("esperadas", [0, 1, 3])
def test_nao_apaga_se_a_quantidade_nao_confere(banco, esperadas):
    with pytest.raises(ValueError, match="nada foi apagado"):
        apagar_obsoletas(banco, ARQUIVO_NOVO, esperadas)

    assert titulos(banco) == ["a", "b", "c"]


def test_apaga_so_as_obsoletas(banco):
    assert apagar_obsoletas(banco, ARQUIVO_NOVO, 2) == 2
    assert titulos(banco) == ["a"]
