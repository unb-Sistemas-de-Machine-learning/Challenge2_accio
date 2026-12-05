import pytest

from receitas.ingredientes import interpretar_item, padronizar_ingredientes


@pytest.mark.parametrize(
    ("texto", "quantidade", "unidade"),
    [
        ("1.0 cup tyson grilled chicken breast strips", 1.0, "cup"),
        ("0.5 teaspoon olive oil", 0.5, "teaspoon"),
        ("3.0 tablespoon feta cheese", 3.0, "tablespoon"),
        ("1.0 pinch kosher salt", 1.0, "pinch"),
        ("9.0 ounce buckwheat noodles", 9.0, "ounce"),
        ("3.0 carrots", 3.0, None),
        ("12 oz broccoli", 12.0, "ounce"),
        ("1/2 tablespoon corn starch", 0.5, "tablespoon"),
        ("2 tbsp reduced sodium soy sauce", 2.0, "tablespoon"),
        ("1/8 tsp freshly ground black pepper", 0.125, "teaspoon"),
        ("1 1/2 cups chopped onion", 1.5, "cup"),
        ("2-3 cloves garlic", 2.5, "clove"),
        ("2 to 4 slices bread", 3.0, "slice"),
        ("½ cup sugar", 0.5, "cup"),
        ("1 ½ lbs ground beef", 1.5, "pound"),
        ("1 10 ounce jar mild harissa sauce", 10.0, "ounce"),
        ("2 15 ounce can chickpeas", 30.0, "ounce"),
        ("1 (14.5 oz.) can diced tomatoes", 14.5, "ounce"),
        ("1 can black beans", 1.0, "can"),
        ("500g flour", 500.0, "gram"),
        ("2 Tbsp. butter", 2.0, "tablespoon"),
        ("8 fl oz milk", 8.0, "fluid_ounce"),
        ("1 large egg", 1.0, None),
        ("1 tomato", 1.0, None),
    ],
)
def test_interpreta_quantidade_e_unidade(texto, quantidade, unidade):
    assert interpretar_item(texto) == (quantidade, unidade)


@pytest.mark.parametrize(
    "texto", ["kosher salt", "juice of 1/2 lemon", "salt and pepper to taste"]
)
def test_item_sem_quantidade_no_inicio_fica_sem_quantidade_e_unidade(texto):
    assert interpretar_item(texto) == (None, None)


def test_padroniza_usando_o_ner_como_nome():
    itens = padronizar_ingredientes(
        "1.0 cup Greek yogurt, kosher salt", "Greek Yogurt, kosher salt"
    )

    assert itens == [
        {
            "texto": "1.0 cup Greek yogurt",
            "quantidade": 1.0,
            "unidade": "cup",
            "nome": "greek yogurt",
        },
        {
            "texto": "kosher salt",
            "quantidade": None,
            "unidade": None,
            "nome": "kosher salt",
        },
    ]


def test_sem_alinhamento_com_o_ner_o_nome_fica_vazio():
    itens = padronizar_ingredientes("1 egg, 2 cups milk", "egg")

    assert [item["nome"] for item in itens] == [None, None]
    assert [item["quantidade"] for item in itens] == [1.0, 2.0]
