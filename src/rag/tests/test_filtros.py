import pytest

from receitas.filtros import Filtros, montar_filtros


def test_sem_filtros_nao_restringe():
    assert montar_filtros(Filtros()) == ("TRUE", {})


def test_valores_vao_como_parametros_e_nao_no_sql():
    perigoso = "x'; DROP TABLE receitas; --"

    condicao, parametros = montar_filtros(
        Filtros(culinaria=perigoso, ingredientes=(perigoso,), despensa=(perigoso,))
    )

    assert perigoso not in condicao
    assert list(parametros.values()) == [perigoso] * 3


def test_maximo_zero_tambem_filtra():
    condicao, parametros = montar_filtros(Filtros(acucar_max=0))

    assert condicao == "acucar_g <= %(acucar_max)s"
    assert parametros == {"acucar_max": 0}


@pytest.mark.parametrize("campo", ["ingredientes", "despensa"])
@pytest.mark.parametrize("valor", [("egg", " "), "egg"])
def test_recusa_lista_de_ingredientes_invalida(campo, valor):
    with pytest.raises(ValueError, match=campo):
        montar_filtros(Filtros(**{campo: valor}))
