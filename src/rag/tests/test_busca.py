import pytest

from receitas.busca import LIMITE_PADRAO, buscar
from receitas.carga import carregar
from receitas.embeddings import DIMENSAO, gerar_embeddings
from receitas.esquema import aplicar_esquema
from receitas.filtros import Filtros

TERMOS_DO_VETOR = ("chicken", "chocolate", "egg", "tomato", "fish")

RECEITAS = {
    "chicken fried rice": "chicken, rice, eggs",
    "chicken noodle soup": "chicken broth, egg noodles",
    "grilled chicken salad": "chicken breast, lettuce",
    "chocolate cake": "chocolate, flour, eggs",
    "chocolate mousse": "dark chocolate, cream",
    "tomato soup": "tomatoes, onion",
    "tomato pasta": "tomato sauce, pasta",
    "grilled fish": "fish, lemon",
    "fish tacos": "fish, tortillas",
    "spinach omelette": "eggs, spinach",
    "eggplant bake": "eggplant, cheese",
    "banana smoothie": "banana, milk",
    "apple pie": "apples, flour",
    "mushroom risotto": "mushrooms, arborio rice",
    "bean tacos": "black beans, tortillas",
    "greek salad": "cucumber, feta",
    "beef stew": "beef, potatoes",
    "pancakes": "flour, milk, eggs",
    "garlic bread": "bread, garlic",
    "lemon tart": "lemon, sugar",
    "carrot cake": "carrots, flour",
    "rice pudding": "rice, milk",
    "potato salad": "potatoes, mayonnaise",
    "onion rings": "onion, flour",
}


def codificar_falso(textos):
    vetores = []
    for texto in textos:
        vetor = [float(termo in texto.lower()) for termo in TERMOS_DO_VETOR]
        vetores.append(vetor + [0.1] + [0.0] * (DIMENSAO - len(vetor) - 1))
    return vetores


@pytest.fixture
def banco(conexao):
    aplicar_esquema(conexao)
    linhas = [
        {
            "uid": nome,
            "name": nome,
            "description": "",
            "link": "",
            "ner": ner,
            "ingredients": ner,
            "steps": "cook it .",
        }
        for nome, ner in RECEITAS.items()
    ]
    carregar(conexao, linhas)
    gerar_embeddings(conexao, codificar_falso)
    return conexao


def titulos(banco, consulta, **filtros):
    candidatas = buscar(banco, consulta, codificar_falso, Filtros(**filtros))
    return [c.receita["titulo"] for c in candidatas]


def anotar(banco, titulo, **colunas):
    atribuicoes = ", ".join(f"{coluna} = %s" for coluna in colunas)
    banco.execute(
        f"UPDATE receitas SET {atribuicoes} WHERE titulo = %s",
        (*colunas.values(), titulo),
    )


def test_devolve_os_20_melhores_em_ordem(banco):
    candidatas = buscar(banco, "chicken rice", codificar_falso)

    pontuacoes = [c.pontuacao for c in candidatas]
    assert len(candidatas) == LIMITE_PADRAO == 20
    assert pontuacoes == sorted(pontuacoes, reverse=True)
    assert candidatas[0].receita["titulo"] == "chicken fried rice"
    assert set(candidatas[0].posicoes) == {"lexical", "trigrama", "vetorial"}


def test_basta_um_termo_para_entrar_na_lista_lexical(banco):
    candidatas = buscar(banco, "quick dinner with banana", codificar_falso)

    [banana] = [c for c in candidatas if c.receita["titulo"] == "banana smoothie"]
    assert "lexical" in banana.posicoes


def test_erro_de_digitacao_e_achado_pelo_trigrama(banco):
    candidatas = buscar(banco, "chiken fryed rice", codificar_falso)

    [achada] = [c for c in candidatas if c.receita["titulo"] == "chicken fried rice"]
    assert "trigrama" in achada.posicoes


@pytest.mark.parametrize(
    ("filtro", "colunas"),
    [
        ({"culinaria": "Italian"}, {"culinaria": "italian"}),
        ({"categoria": "jantar"}, {"categoria": "jantar"}),
        ({"tempo_max": 30}, {"tempo_min": 30}),
        ({"kcal_max": 500}, {"kcal": 450}),
        ({"gordura_max": 10}, {"gordura_g": 8}),
        ({"acucar_max": 5}, {"acucar_g": 0}),
    ],
)
def test_filtro_vale_para_todas_as_listas_e_ignora_sem_dado(banco, filtro, colunas):
    anotar(banco, "apple pie", **colunas)

    assert titulos(banco, "chicken fried rice", **filtro) == ["apple pie"]


@pytest.mark.parametrize(
    ("filtro", "coluna", "valor"),
    [
        ({"tempo_max": 30}, "tempo_min", 31),
        ({"kcal_max": 500}, "kcal", 501),
        ({"culinaria": "italian"}, "culinaria", "mexican"),
    ],
)
def test_filtro_exclui_quem_nao_atende(banco, filtro, coluna, valor):
    anotar(banco, "chicken fried rice", **{coluna: valor})

    assert titulos(banco, "chicken fried rice", **filtro) == []


def test_filtros_se_acumulam(banco):
    anotar(banco, "apple pie", categoria="lanche", tempo_min=10)
    anotar(banco, "pancakes", categoria="lanche", tempo_min=60)

    assert titulos(banco, "pie", categoria="lanche", tempo_max=20) == ["apple pie"]


def test_ingredientes_exige_todos(banco):
    assert titulos(banco, "dinner", ingredientes=("chicken", "rice")) == [
        "chicken fried rice"
    ]


def test_ingrediente_casa_plural_sem_casar_outra_palavra(banco):
    achadas = titulos(banco, "dinner", ingredientes=("egg",))

    assert "spinach omelette" in achadas
    assert "eggplant bake" not in achadas


def test_ingrediente_composto_nao_atravessa_dois_itens(banco):
    anotar(banco, "garlic bread", ner_texto="chicken, broth")

    assert titulos(banco, "soup", ingredientes=("chicken broth",)) == [
        "chicken noodle soup"
    ]


def test_ingrediente_so_no_titulo_nao_conta(banco):
    anotar(banco, "fish tacos", ner_texto="tortillas")

    assert titulos(banco, "fish", ingredientes=("fish",)) == ["grilled fish"]


def test_despensa_aceita_qualquer_um_dos_itens(banco):
    assert set(titulos(banco, "dinner", despensa=("banana", "beef"))) == {
        "banana smoothie",
        "beef stew",
    }


def test_texto_malicioso_e_tratado_como_dado(banco):
    perigoso = "'; DROP TABLE receitas; --"

    buscar(banco, perigoso, codificar_falso)
    assert titulos(banco, "pie", culinaria=perigoso) == []

    assert banco.execute("SELECT count(*) FROM receitas").fetchone()[0] == 24


def test_ajustes_da_busca_nao_vazam_da_transacao(banco):
    buscar(banco, "chicken", codificar_falso)

    atual = banco.execute("SELECT current_setting('hnsw.ef_search')").fetchone()[0]
    assert atual == "40"


def test_recusa_consulta_vazia(banco):
    with pytest.raises(ValueError, match="vazia"):
        buscar(banco, "   ", codificar_falso)


def test_rerank_reordena_20_candidatas_e_devolve_5(banco):
    recebidos = []

    def reordenar_falso(consulta, textos):
        recebidos.append((consulta, list(textos)))
        return [10.0 if "tomato pasta" in texto else 1.0 for texto in textos]

    candidatas = buscar(
        banco, "chicken rice", codificar_falso, reordenar=reordenar_falso
    )

    assert len(recebidos) == 1
    assert recebidos[0][0] == "chicken rice"
    assert len(recebidos[0][1]) == LIMITE_PADRAO == 20
    assert len(candidatas) == 5
    assert candidatas[0].receita["titulo"] == "tomato pasta"
    assert candidatas[0].pontuacao == pytest.approx(10.0)
    assert "rrf" in candidatas[0].posicoes
    assert "hash" in candidatas[0].receita


def test_busca_somente_vetorial_usa_apenas_lista_vetorial(banco):
    candidatas = buscar(
        banco, "chicken", codificar_falso, limite=5, listas=("vetorial",)
    )

    assert len(candidatas) == 5
    assert all(set(c.posicoes) == {"vetorial"} for c in candidatas)


def test_recusa_lista_desconhecida_ou_vazia(banco):
    with pytest.raises(ValueError, match="desconhecidas"):
        buscar(banco, "chicken", codificar_falso, listas=("inexistente",))
    with pytest.raises(ValueError, match="ao menos uma"):
        buscar(banco, "chicken", codificar_falso, listas=())
