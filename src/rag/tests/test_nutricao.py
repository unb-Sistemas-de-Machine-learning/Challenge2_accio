import pytest

from receitas.esquema import aplicar_esquema
from receitas.nutricao import (
    Referencia,
    calcular_nutricao,
    gramas_do_item,
    nutricao_da_receita,
)

OVO = Referencia(
    por_100g={
        "kcal": 143,
        "proteina_g": 13,
        "gordura_g": 8.9,
        "carboidrato_g": 1.6,
        "acucar_g": 0.4,
    },
    estimada=False,
    gramas_por_xicara=243,
    gramas_por_unidade=50,
)
BAUNILHA = Referencia(
    por_100g={
        "kcal": 288,
        "proteina_g": 0,
        "gordura_g": 0,
        "carboidrato_g": 13,
        "acucar_g": 13,
    },
    estimada=True,
    gramas_por_xicara=208,
    gramas_por_unidade=None,
)


@pytest.mark.parametrize(
    ("quantidade", "unidade", "gramas"),
    [
        (2, None, 100),
        (1, "cup", 243),
        (2, "tablespoon", 243 / 8),
        (1, "pound", 453.6),
        (100, "gram", 100),
        (None, "cup", None),
    ],
)
def test_converte_quantidade_e_unidade_em_gramas(quantidade, unidade, gramas):
    item = {"quantidade": quantidade, "unidade": unidade}

    assert gramas_do_item(item, OVO) == pytest.approx(gramas)


def test_unidade_contada_sem_peso_conhecido_fica_sem_gramas():
    assert gramas_do_item({"quantidade": 1, "unidade": "slice"}, BAUNILHA) is None


def test_soma_os_nutrientes_dos_itens():
    itens = [{"nome": "egg", "quantidade": 2, "unidade": None}]

    totais, estimada = nutricao_da_receita(itens, {"egg": OVO})

    assert totais["kcal"] == 143.0
    assert totais["proteina_g"] == 13.0
    assert estimada is False


def test_marca_estimada_quando_estimativas_pesam_nas_calorias():
    itens = [
        {"nome": "egg", "quantidade": 1, "unidade": None},
        {"nome": "vanilla", "quantidade": 1, "unidade": "tablespoon"},
    ]

    _, estimada = nutricao_da_receita(itens, {"egg": OVO, "vanilla": BAUNILHA})

    assert estimada is True


def test_pitada_de_estimativa_nao_marca_a_receita():
    itens = [
        {"nome": "egg", "quantidade": 4, "unidade": None},
        {"nome": "vanilla", "quantidade": 1, "unidade": "pinch"},
    ]

    _, estimada = nutricao_da_receita(itens, {"egg": OVO, "vanilla": BAUNILHA})

    assert estimada is False


def test_item_com_quantidade_sem_conversao_marca_estimada():
    itens = [{"nome": "vanilla", "quantidade": 1, "unidade": "slice"}]

    _, estimada = nutricao_da_receita(itens, {"vanilla": BAUNILHA})

    assert estimada is True


def test_item_sem_quantidade_ou_sem_mapa_e_ignorado():
    itens = [
        {"nome": "egg", "quantidade": None, "unidade": None},
        {"nome": "desconhecido", "quantidade": 1, "unidade": "cup"},
    ]

    totais, estimada = nutricao_da_receita(itens, {"egg": OVO})

    assert totais["kcal"] == 0
    assert estimada is False


def test_calcula_total_e_valor_por_porcao_quando_ha_porcoes(conexao):
    aplicar_esquema(conexao)
    conexao.execute(
        "INSERT INTO alimentos_nutricao (id, nome, categoria, kcal, proteina_g, gordura_g,"
        " carboidrato_g, acucar_g) VALUES (1, 'Ovo', 'Ovos', 143, 13, 8.9, 1.6, 0.4)"
    )
    conexao.execute(
        "INSERT INTO mapa_ingredientes (nome, alimento_id, gramas_por_unidade, modelo)"
        " VALUES ('egg', 1, 50, 'teste')"
    )
    for letra, porcoes in (("a", 2), ("b", None), ("c", 20)):
        conexao.execute(
            "INSERT INTO receitas (hash, uid_origem, fonte, titulo, ingredientes_texto,"
            " ner_texto, instrucoes, ingredientes, porcoes) VALUES"
            " (repeat(%s, 64), 'u', '', 't', 'x', '', 'x',"
            """ '[{"nome": "egg", "quantidade": 4, "unidade": null}]', %s)""",
            (letra, porcoes),
        )

    assert calcular_nutricao(conexao) == {
        "receitas": 3,
        "estimadas": 0,
        "fora_da_faixa": 1,
    }

    linhas = conexao.execute(
        "SELECT porcoes, (nutricao_total->>'kcal')::numeric, kcal FROM receitas"
        " ORDER BY porcoes NULLS LAST"
    ).fetchall()
    assert [(p, float(t), k and float(k)) for p, t, k in linhas] == [
        (2, 286.0, 143.0),
        (20, 286.0, None),
        (None, 286.0, None),
    ]
