import pytest
from conftest import id_da_receita
from falsos import codificar_falso

from agentes.ferramentas.receitas import (
    RESULTADOS_POR_BUSCA,
    criar_ferramentas_de_receitas,
    mesmo_produto,
)


@pytest.fixture
def ferramentas(receitas, abrir_conexao):
    tools = criar_ferramentas_de_receitas(abrir_conexao, codificar_falso)
    return {tool.name: tool for tool in tools}


def test_busca_devolve_no_maximo_cinco_receitas_com_o_que_citar(ferramentas, receitas):
    resultado = ferramentas["buscar_receitas"].invoke({"consulta": "chicken rice"})

    assert 0 < len(resultado) <= RESULTADOS_POR_BUSCA
    primeira = resultado[0]
    assert primeira["titulo"] == "chicken fried rice"
    assert primeira["id"] == id_da_receita(receitas, "chicken fried rice")
    assert primeira["ingredientes"] == "chicken, rice, eggs"
    assert primeira["link"].startswith("https://")
    assert None not in primeira.values()


def test_filtro_de_ingredientes_exige_todos(ferramentas):
    resultado = ferramentas["buscar_receitas"].invoke(
        {"consulta": "soup", "ingredientes": ["lentils", "onion"]}
    )

    assert [r["titulo"] for r in resultado] == ["lentil soup"]


def test_com_algum_de_exige_pelo_menos_um(ferramentas):
    resultado = ferramentas["buscar_receitas"].invoke(
        {"consulta": "dinner", "com_algum_de": ["banana"]}
    )

    assert [r["titulo"] for r in resultado] == ["banana smoothie"]


def test_filtro_de_tempo_considera_o_tempo_da_receita(ferramentas, receitas):
    receitas.execute("UPDATE receitas SET tempo_min = 20 WHERE titulo = 'tomato soup'")
    receitas.execute("UPDATE receitas SET tempo_min = 90 WHERE titulo = 'tomato pasta'")

    resultado = ferramentas["buscar_receitas"].invoke(
        {"consulta": "tomato", "tempo_max": 30}
    )

    assert [r["titulo"] for r in resultado] == ["tomato soup"]
    assert resultado[0]["tempo_min"] == 20


def test_consulta_vazia_volta_como_erro_para_o_modelo(ferramentas):
    resultado = ferramentas["buscar_receitas"].invoke({"consulta": "  "})

    assert resultado == [{"erro": "A consulta não pode ser vazia"}]


def test_busca_vazia_por_causa_de_filtro_avisa_o_modelo_para_nao_insistir(ferramentas):
    resultado = ferramentas["buscar_receitas"].invoke(
        {"consulta": "tomato", "tempo_max": 1}
    )

    assert len(resultado) == 1
    assert "tempo_max" in resultado[0]["aviso"]


def test_cruzamento_separa_o_que_tem_do_que_falta(ferramentas, receitas):
    resultado = ferramentas["cruzar_com_despensa"].invoke(
        {
            "receita_id": id_da_receita(receitas, "chicken fried rice"),
            "itens_da_despensa": ["chicken", "rice"],
        }
    )

    assert resultado["tem"] == ["chicken", "rice"]
    assert resultado["falta"] == ["eggs"]
    assert resultado["cobertura"] == 0.67


def test_cruzamento_ignora_plural_e_caixa(ferramentas, receitas):
    resultado = ferramentas["cruzar_com_despensa"].invoke(
        {
            "receita_id": id_da_receita(receitas, "pancakes"),
            "itens_da_despensa": ["Egg", "MILK", "flour"],
        }
    )

    assert resultado["falta"] == []
    assert resultado["cobertura"] == 1.0


def test_agua_e_sal_sao_assumidos_e_nao_faltam(ferramentas, receitas):
    resultado = ferramentas["cruzar_com_despensa"].invoke(
        {
            "receita_id": id_da_receita(receitas, "lentil soup"),
            "itens_da_despensa": ["lentils"],
        }
    )

    assert resultado["tem"] == ["lentils"]
    assert resultado["falta"] == ["onion"]
    assert resultado["assumidos"] == ["water", "salt"]


def test_cruzamento_com_despensa_vazia_lista_tudo_como_falta(ferramentas, receitas):
    resultado = ferramentas["cruzar_com_despensa"].invoke(
        {
            "receita_id": id_da_receita(receitas, "banana smoothie"),
            "itens_da_despensa": [],
        }
    )

    assert resultado["tem"] == []
    assert resultado["falta"] == ["banana", "milk"]
    assert resultado["cobertura"] == 0.0


def test_receita_inexistente_volta_como_erro(ferramentas):
    cruzar = ferramentas["cruzar_com_despensa"].invoke(
        {"receita_id": 999999, "itens_da_despensa": ["rice"]}
    )
    ver = ferramentas["ver_receita"].invoke({"receita_id": 999999})

    assert "não encontrada" in cruzar["erro"]
    assert "não encontrada" in ver["erro"]


def test_ver_receita_devolve_o_modo_de_preparo(ferramentas, receitas):
    resultado = ferramentas["ver_receita"].invoke(
        {"receita_id": id_da_receita(receitas, "pancakes")}
    )

    assert resultado["titulo"] == "pancakes"
    assert resultado["modo_de_preparo"]
    assert resultado["ingredientes_com_quantidade"]


def test_item_mais_especifico_da_despensa_cobre_o_ingrediente_generico(
    ferramentas, receitas
):
    resultado = ferramentas["cruzar_com_despensa"].invoke(
        {
            "receita_id": id_da_receita(receitas, "chicken fried rice"),
            "itens_da_despensa": ["chicken breast", "rice", "eggs"],
        }
    )

    assert resultado["falta"] == []


def test_receita_sem_ingrediente_comparavel_nao_afirma_cobertura(ferramentas, receitas):
    receitas.execute(
        "UPDATE receitas SET ner_texto = 'water' WHERE titulo = 'pancakes'"
    )

    resultado = ferramentas["cruzar_com_despensa"].invoke(
        {
            "receita_id": id_da_receita(receitas, "pancakes"),
            "itens_da_despensa": ["rice"],
        }
    )

    assert resultado["cobertura"] is None


def test_com_reordenador_a_busca_segue_a_ordem_dele(receitas, abrir_conexao):
    def prefere_sopa(_consulta, textos):
        return [1.0 if "soup" in texto else 0.0 for texto in textos]

    tools = criar_ferramentas_de_receitas(abrir_conexao, codificar_falso, prefere_sopa)
    busca = next(t for t in tools if t.name == "buscar_receitas")

    resultado = busca.invoke({"consulta": "chicken rice"})

    assert len(resultado) <= RESULTADOS_POR_BUSCA
    assert "soup" in resultado[0]["titulo"]


@pytest.mark.parametrize(
    "ingrediente, item",
    [
        ("unsweetened almond milk", "milk"),
        ("non dairy milk", "milk"),
        ("spring onions", "onion"),
        ("french fried onions", "onion"),
        ("tomato paste", "tomatoes"),
        ("tomato pure", "tomatoes"),
        ("ragu pasta sauce", "pasta"),
        ("green beans", "beans"),
        ("sun dried tomatoes", "tomatoes"),
        ("peeled sweet potatoes", "potatoes"),
        ("brown rice noodles", "rice"),
        ("rice noodles", "noodles"),
        ("knorr rice sides buffalo chicken", "rice"),
        ("basic egg pasta dough", "pasta"),
        ("chicken broth", "chicken"),
        ("tomatoes", "tomato sauce"),
    ],
)
def test_produto_derivado_nao_conta_como_o_ingrediente(ingrediente, item):
    assert not mesmo_produto(ingrediente, item)


@pytest.mark.parametrize(
    "ingrediente, item",
    [
        ("boneless skinless chicken breasts", "chicken"),
        ("diced red onion", "onion"),
        ("roma tomatoes", "tomatoes"),
        ("2 milk", "milk"),
        ("unsweetened almond milk", "almond milk"),
        ("rolled oats", "oats"),
        ("soy sauce", "soy sauce"),
    ],
)
def test_variedade_do_mesmo_alimento_continua_contando(ingrediente, item):
    assert mesmo_produto(ingrediente, item)
