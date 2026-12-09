import json

import pytest
from conftest import CONFIG_DO_USUARIO, USUARIO, id_da_receita
from falsos import ModeloFalso, chamada, codificar_falso
from langchain_core.messages import AIMessage, ToolMessage

from agentes.prompts import carregar_prompt
from agentes.receitas import (
    CHAMADAS_POR_TOOL_POR_TURNO,
    RespostaDeReceitas,
    criar_agente_de_receitas,
    cruzamentos_do_turno,
    receitas_citadas_validas,
)


def _ferramentas_usadas(resultado) -> list[str]:
    return [m.name for m in resultado["messages"] if isinstance(m, ToolMessage)]


@pytest.fixture
def criar(receitas, abrir_conexao):
    def _criar(modelo):
        return criar_agente_de_receitas(modelo, abrir_conexao, codificar_falso)

    return _criar


def test_o_prompt_declara_a_versao_e_pede_a_busca_em_ingles():
    texto, versao = carregar_prompt("receitas")

    assert versao == "receitas-v5"
    assert "inglês" in texto
    assert "{hoje}" in texto


def test_laco_consulta_busca_e_responde(criar):
    modelo = ModeloFalso(
        respostas=[
            chamada("consultar_despensa"),
            chamada("buscar_receitas", consulta="chicken rice dinner"),
            chamada(
                "RespostaDeReceitas",
                resposta="Sugiro o arroz frito com frango (chicken fried rice).",
                receitas_citadas=[1],
            ),
        ]
    )
    agente = criar(modelo)

    resultado = agente.invoke(
        {"messages": [("user", "algo com frango e arroz")]}, CONFIG_DO_USUARIO
    )

    assert _ferramentas_usadas(resultado) == [
        "consultar_despensa",
        "buscar_receitas",
        "RespostaDeReceitas",
    ]
    busca = next(
        m for m in resultado["messages"] if getattr(m, "name", "") == "buscar_receitas"
    )
    assert "chicken fried rice" in busca.content
    assert "chicken fried rice" in resultado["structured_response"].resposta


def test_a_busca_alem_do_limite_do_turno_volta_como_erro_e_nao_roda(criar):
    limite = CHAMADAS_POR_TOOL_POR_TURNO["buscar_receitas"]
    modelo = ModeloFalso(
        respostas=[
            *(
                chamada("buscar_receitas", consulta="chicken")
                for _ in range(limite + 1)
            ),
            chamada("RespostaDeReceitas", resposta="Não achei.", receitas_citadas=[]),
        ]
    )

    resultado = criar(modelo).invoke(
        {"messages": [("user", "jantar com frango")]}, CONFIG_DO_USUARIO
    )

    buscas = [
        m
        for m in resultado["messages"]
        if isinstance(m, ToolMessage) and m.name == "buscar_receitas"
    ]
    assert len(buscas) == limite + 1
    assert "limit" in buscas[-1].content
    assert resultado["structured_response"].resposta == "Não achei."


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
        "RespostaDeReceitas",
    }


def test_o_que_posso_cozinhar_usa_a_despensa_real_a_busca_e_o_cruzamento(
    criar, receitas
):
    receitas.execute(
        "INSERT INTO itens_despensa (nome, quantidade, unidade, origem, usuario_id) "
        "VALUES ('arroz', 1, 'KG', 'manual', %(u)s), ('ovos', 6, 'UN', 'manual', %(u)s)",
        {"u": USUARIO},
    )
    alvo = id_da_receita(receitas, "chicken fried rice")
    modelo = ModeloFalso(
        respostas=[
            chamada("consultar_despensa"),
            chamada("buscar_receitas", consulta="chicken fried rice"),
            chamada(
                "cruzar_com_despensa",
                receita_id=alvo,
                itens_da_despensa=["rice", "eggs"],
            ),
            AIMessage(content=f"Falta o frango para o arroz frito (id {alvo})."),
        ]
    )
    agente = criar(modelo)

    resultado = agente.invoke(
        {"messages": [("user", "o que posso cozinhar hoje?")]}, CONFIG_DO_USUARIO
    )

    por_ferramenta = {
        m.name: m.content for m in resultado["messages"] if isinstance(m, ToolMessage)
    }
    assert '"nome": "arroz"' in por_ferramenta["consultar_despensa"]
    assert f'"id": {alvo}' in por_ferramenta["buscar_receitas"]
    cruzamento = json.loads(por_ferramenta["cruzar_com_despensa"])
    assert cruzamento["tem"] == ["rice", "eggs"]
    assert cruzamento["falta"] == ["chicken"]


@pytest.mark.parametrize(
    ("perfil", "presente", "ausente"),
    [
        ("pratico", "**prático**", "**nutrição**"),
        ("nutricao", "**nutrição**", "**prático**"),
    ],
)
def test_o_perfil_da_conversa_entra_no_prompt_do_agente(
    criar, perfil, presente, ausente
):
    modelo = ModeloFalso(respostas=[AIMessage(content="ok")])
    agente = criar(modelo)

    agente.invoke(
        {"messages": [("user", "um jantar")]},
        {"configurable": {"usuario_id": USUARIO, "perfil": perfil}},
    )

    sistema = modelo.recebido[0][0].content
    assert presente in sistema and ausente not in sistema


def test_sem_perfil_vale_o_pratico_e_perfil_desconhecido_falha(criar):
    modelo = ModeloFalso(respostas=[AIMessage(content="ok")])
    agente = criar(modelo)

    agente.invoke({"messages": [("user", "oi")]}, CONFIG_DO_USUARIO)
    assert "**prático**" in modelo.recebido[0][0].content

    with pytest.raises(ValueError, match="perfil desconhecido"):
        agente.invoke(
            {"messages": [("user", "oi")]},
            {"configurable": {"usuario_id": USUARIO, "perfil": "dieta"}},
        )


def test_as_versoes_dos_perfis_ficam_no_agente_para_o_rastreio():
    agente = criar_agente_de_receitas(ModeloFalso(), lambda: None, codificar_falso)

    assert agente.versoes_dos_perfis == {
        "pratico": "perfil-pratico-v1",
        "nutricao": "perfil-nutricao-v1",
    }


def _busca(*ids):
    return ToolMessage(
        content=json.dumps([{"id": i, "titulo": f"r{i}"} for i in ids]),
        name="buscar_receitas",
        tool_call_id="b",
    )


def test_so_valem_receitas_que_a_busca_devolveu_sem_repetir_e_no_maximo_tres():
    resposta = RespostaDeReceitas(resposta="...", receitas_citadas=[9, 2, 2, 99, 3, 4])

    assert receitas_citadas_validas(resposta, [_busca(2, 3, 4), _busca(9)]) == [9, 2, 3]


def test_sem_busca_no_turno_nenhuma_receita_e_aceita():
    resposta = RespostaDeReceitas(resposta="...", receitas_citadas=[1, 2])

    assert receitas_citadas_validas(resposta, []) == []


def _cruzamento(receita_id, tem):
    return ToolMessage(
        content=json.dumps({"receita_id": receita_id, "tem": tem, "falta": []}),
        name="cruzar_com_despensa",
        tool_call_id=f"c{receita_id}{tem}",
    )


def test_fica_o_ultimo_cruzamento_de_cada_receita_citada_na_ordem_citada():
    mensagens = [
        _cruzamento(3, ["rice"]),
        _cruzamento(5, ["egg"]),
        _cruzamento(3, ["rice", "chicken"]),
        _cruzamento(8, ["milk"]),
        ToolMessage(
            content="erro qualquer", name="cruzar_com_despensa", tool_call_id="x"
        ),
    ]

    cruzamentos = cruzamentos_do_turno(mensagens, [5, 3])

    assert [(c["receita_id"], c["tem"]) for c in cruzamentos] == [
        (5, ["egg"]),
        (3, ["rice", "chicken"]),
    ]
