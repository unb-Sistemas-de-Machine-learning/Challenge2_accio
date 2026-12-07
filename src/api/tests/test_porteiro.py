import csv
from pathlib import Path

import pytest

from app.servicos import porteiro

CATALOGO = Path(__file__).parents[2] / "ocr" / "gerador" / "dados" / "catalogo.csv"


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
        "SHAMPO SEDA 325ML",
        "DETERGENT YPE",
        "SABONETF DOVE",
        "FRALDA PAMPERS M 40UN",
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
        "FRALDA BOVINA KG",
        "SACOLE DE COCO",
        "CREME AVELA 350G",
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


def test_nenhum_alimento_do_catalogo_e_recusado():
    with CATALOGO.open(encoding="utf-8", newline="") as arquivo:
        produtos = list(csv.DictReader(arquivo, delimiter=";"))
    descricoes = [
        f"{abreviacao} {marca}"
        for produto in produtos
        for abreviacao in produto["abreviacoes"].split("|")
        for marca in [*produto["marcas"].split("|"), *produto["variantes"].split("|")]
    ]

    assert len(descricoes) > 300
    assert [d for d in descricoes if porteiro.classificar(d) is False] == []
