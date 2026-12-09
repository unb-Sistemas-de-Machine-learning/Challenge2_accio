import os

import psycopg
import pytest
from falsos import AgenteFalso, ModeloFalso
from langchain_core.messages import ToolMessage

from agentes.conversa import Acompanhante, preparar_esquema
from agentes.supervisor import Decisao, conversar, criar_supervisor


def test_o_acompanhante_mostra_a_tool_chamada_e_o_resultado():
    linhas = []
    acompanhante = Acompanhante(linhas.append)

    acompanhante.on_tool_start({"name": "buscar_receitas"}, "{'consulta': 'rice'}")
    acompanhante.on_tool_end(ToolMessage("x" * 500, tool_call_id="1"))

    assert linhas[0] == "   · tool buscar_receitas({'consulta': 'rice'})"
    assert linhas[1].startswith("     → xxx") and len(linhas[1]) < 200


def test_o_acompanhante_recebe_os_eventos_do_turno():
    linhas = []
    grafo = criar_supervisor(
        ModeloFalso(decisoes=[Decisao(etapas=["receitas"])]),
        AgenteFalso("-"),
        AgenteFalso("ok"),
    )

    saida = conversar(grafo, "oi", "c1", callbacks=(Acompanhante(linhas.append),))

    assert saida["resposta"] == "ok"


def test_esquema_de_exemplo_isola_a_despensa_e_aponta_a_url_para_ele():
    url_base = os.getenv("TEST_DATABASE_URL")
    if not url_base:
        pytest.skip("defina TEST_DATABASE_URL para os testes com Postgres")

    url = preparar_esquema(url_base, "demo_conversa", True)

    with psycopg.connect(url_base, autocommit=True) as conexao:
        try:
            assert "search_path%3Ddemo_conversa" in url
            total = conexao.execute(
                "SELECT count(*) FROM demo_conversa.itens_despensa"
            ).fetchone()[0]
            assert total == 12
        finally:
            conexao.execute("DROP SCHEMA IF EXISTS demo_conversa CASCADE")
