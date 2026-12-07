from conftest import CONFIG_DO_USUARIO
from falsos import ModeloFalso, chamada
from langchain_core.messages import AIMessage, ToolMessage

from agentes.inventario import criar_agente_de_inventario
from agentes.prompts import carregar_prompt


def _ferramentas_usadas(resultado) -> list[str]:
    return [m.name for m in resultado["messages"] if isinstance(m, ToolMessage)]


def test_o_prompt_declara_a_versao_e_tem_a_data_de_hoje():
    texto, versao = carregar_prompt("inventario")

    assert versao == "inventario-v5"
    assert "{hoje}" in texto


def test_laco_do_agente_consulta_a_despensa_e_responde(abrir_conexao):
    modelo = ModeloFalso(
        respostas=[
            chamada("adicionar_item", nome="arroz", quantidade=2, unidade="KG"),
            chamada("consultar_despensa"),
            AIMessage(content="Você tem 2 kg de arroz."),
        ]
    )
    agente = criar_agente_de_inventario(modelo, abrir_conexao)

    resultado = agente.invoke(
        {"messages": [("user", "acabei de comprar arroz")]}, CONFIG_DO_USUARIO
    )

    assert _ferramentas_usadas(resultado) == ["adicionar_item", "consultar_despensa"]
    assert resultado["messages"][-1].content == "Você tem 2 kg de arroz."


def test_o_modelo_recebe_o_prompt_com_a_data_preenchida(abrir_conexao):
    modelo = ModeloFalso(respostas=[AIMessage(content="ok")])
    agente = criar_agente_de_inventario(modelo, abrir_conexao)

    agente.invoke({"messages": [("user", "oi")]})

    sistema = modelo.recebido[0][0].content
    assert "agente de Inventário" in sistema
    assert "{hoje}" not in sistema
