import pytest

from app.servicos import porteiro


@pytest.mark.parametrize(
    "descricao",
    [
        "DET YPE NEUTRO 500ML",
        "Sabão em pó OMO 1kg",
        "PAP.HIG NEVE 12UN",
        "AGUA SANITARIA 2L",
        "DIPIRONA 500MG 10CPR",
        "RACAO CAO ADULTO 3KG",
        "BUFFET KG",
    ],
)
def test_recusa_o_que_nao_e_alimento(descricao):
    assert porteiro.classificar(descricao) is False


@pytest.mark.parametrize(
    "descricao",
    [
        "LEITE INT PARM 1L",
        "AGUA MINERAL 1,5L",
        "CERVEJA SEM ALCOOL 350ML",
        "BISC RECH SAB MORANGO",
        "CAFE CAPS 10UN",
        "DETOX SUCO VERDE",
        "ALGODAO DOCE",
        None,
    ],
)
def test_deixa_o_usuario_decidir_o_restante(descricao):
    assert porteiro.classificar(descricao) is None


@pytest.mark.parametrize(
    ("classificacoes", "esperado"),
    [
        ([None, None, False], True),
        ([None, False], True),
        ([False, False, None], False),
        ([], True),
    ],
)
def test_nota_com_maioria_de_nao_alimentos_nao_parece_de_mercado(
    classificacoes, esperado
):
    assert porteiro.parece_de_mercado(classificacoes) is esperado
