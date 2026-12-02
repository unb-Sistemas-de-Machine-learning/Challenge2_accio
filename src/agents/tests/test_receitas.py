import pytest
from falsos import ModeloFalso, chamada, codificar_falso
from langchain_core.messages import AIMessage, ToolMessage

from agentes.prompts import carregar_prompt
from agentes.receitas import criar_agente_de_receitas


def _ferramentas_usadas(resultado) -> list[str]:
    return [m.name for m in resultado["messages"] if isinstance(m, ToolMessage)]


@pytest.fixture
def criar(receitas, abrir_conexao):
    def _criar(modelo):
        return criar_agente_de_receitas(modelo, abrir_conexao, codificar_falso)

    return _criar


def test_o_prompt_declara_a_versao_e_pede_a_busca_em_ingles():
    texto, versao = carregar_prompt("receitas")

    assert versao == "receitas-v3"
    assert "inglês" in texto
    assert "{hoje}" in texto


def test_laco_busca_cruza_e_responde_citando_a_receita(criar):
    modelo = ModeloFalso(
        respostas=[
            chamada("consultar_despensa"),
            chamada("buscar_receitas", consulta="chicken rice dinner"),
            AIMessage(content="Sugiro o arroz frito com frango (chicken fried rice)."),
        ]
    )
    agente = criar(modelo)

    resultado = agente.invoke({"messages": [("user", "algo com frango e arroz")]})

    assert _ferramentas_usadas(resultado) == ["consultar_despensa", "buscar_receitas"]
    busca = next(
        m for m in resultado["messages"] if getattr(m, "name", "") == "buscar_receitas"
    )
    assert "chicken fried rice" in busca.content
    assert "chicken fried rice" in resultado["messages"][-1].content


def test_o_modelo_recebe_as_quatro_ferramentas_e_o_prompt(criar):
    modelo = ModeloFalso(respostas=[AIMessage(content="ok")])
    agente = criar(modelo)

    agente.invoke({"messages": [("user", "oi")]})

    sistema = modelo.recebido[0][0].content
    assert "agente de Receitas" in sistema
    assert "{hoje}" not in sistema
    assert set(modelo.ferramentas) == {
        "consultar_despensa",
        "buscar_receitas",
        "ver_receita",
        "cruzar_com_despensa",
    }
