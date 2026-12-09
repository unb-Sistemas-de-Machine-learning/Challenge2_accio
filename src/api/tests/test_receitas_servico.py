from decimal import Decimal

from app.modelos import ReceitaCitada
from app.servicos.receitas import _calcular_desconto


def _receita(*ingredientes: tuple[str, str]) -> ReceitaCitada:
    return ReceitaCitada.model_validate(
        {
            "id": 1504,
            "titulo": "Arroz",
            "descricao": "Arroz simples.",
            "link": None,
            "ingredientes_que_tenho": [
                {"nome": nome, "quantidade": quantidade}
                for nome, quantidade in ingredientes
            ],
            "ingredientes_que_faltam": [],
            "porcoes": 2,
            "tempo_preparo_min": 20,
            "modo_preparo": ["Cozinhe."],
            "valores_nutricionais": {
                "calorias_kcal": None,
                "proteinas_g": None,
                "carboidratos_g": None,
                "gorduras_totais_g": None,
                "gorduras_saturadas_g": None,
                "fibras_g": None,
                "acucares_g": None,
                "sodio_mg": None,
                "estimada": True,
            },
        }
    )


def test_desconta_gramas_convertendo_para_quilogramas():
    resultado, restantes = _calcular_desconto(
        _receita(("arroz", "500 g")),
        [
            {
                "id": 1,
                "nome": "arroz",
                "nome_tbca": None,
                "quantidade": Decimal("1.000"),
                "unidade": "KG",
            }
        ],
    )

    assert resultado.descontados[0].quantidade_descontada == 0.5
    assert restantes == {1: Decimal("0.500")}


def test_usa_massa_conhecida_em_parenteses_e_ignora_unidade_sem_conversao():
    resultado, restantes = _calcular_desconto(
        _receita(("arroz", "2 xícaras (300 g)"), ("sal", "1 colher de chá")),
        [
            {
                "id": 1,
                "nome": "arroz",
                "nome_tbca": None,
                "quantidade": Decimal(500),
                "unidade": "G",
            }
        ],
    )

    assert resultado.descontados[0].quantidade_descontada == 300
    assert resultado.ignorados[0].motivo == "quantidade_ou_unidade_nao_compativel"
    assert restantes == {1: Decimal("200.000")}


def test_nao_desconta_correspondencia_ambigua_ou_estoque_insuficiente():
    resultado, restantes = _calcular_desconto(
        _receita(("ovos", "2 unidades"), ("arroz", "2 kg")),
        [
            {
                "id": 1,
                "nome": "ovos",
                "nome_tbca": None,
                "quantidade": Decimal(4),
                "unidade": "UN",
            },
            {
                "id": 2,
                "nome": "ovos",
                "nome_tbca": None,
                "quantidade": Decimal(4),
                "unidade": "UN",
            },
            {
                "id": 3,
                "nome": "arroz",
                "nome_tbca": None,
                "quantidade": Decimal(1),
                "unidade": "KG",
            },
        ],
    )

    assert resultado.descontados == []
    assert {item.motivo for item in resultado.ignorados} == {
        "correspondencia_ambigua",
        "quantidade_insuficiente_na_despensa",
    }
    assert restantes == {}
