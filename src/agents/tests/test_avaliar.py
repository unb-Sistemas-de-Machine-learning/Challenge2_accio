import json
import os
from uuid import uuid4

import pytest
from conftest import USUARIO
from falsos import AgenteFalso, ModeloFalso, chamada
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, LLMResult

from agentes import avaliar
from agentes.conversa import preparar_esquema
from agentes.inventario import criar_agente_de_inventario
from agentes.supervisor import Decisao, conversar, criar_supervisor

BASE = [("ovos", 6), ("arroz", 2)]


def test_despensa_confere_o_efeito_pedido_e_o_que_nao_devia_mudar():
    assert avaliar.despensa_como_esperado(BASE, [("Ovo", 4), ("arroz", 2)], {"ovos": 4})
    assert avaliar.despensa_como_esperado(BASE, [("arroz", 2)], {"ovos": None})
    assert avaliar.despensa_como_esperado(
        BASE, [("ovos", 6), ("arroz", 2), ("arroz", 2)], {"arroz": 4}
    )
    assert not avaliar.despensa_como_esperado(BASE, [("ovos", 6)], {})


def test_separa_para_revisar_o_que_nao_cita_a_despensa():
    marcados = ["2 ovos", "sal a gosto", "filé de frango", "queijo parmesão"]

    suspeitos = avaliar.fora_da_despensa(marcados, ["ovos", "peito de frango"])

    assert suspeitos == ["queijo parmesão"]


def test_custo_cobra_o_cache_mais_barato():
    chamadas = [{"entrada": 1_000_000, "cache": 400_000, "saida": 500_000}]

    preco = {"entrada": 1.0, "cache": 0.1, "saida": 2.0}

    assert avaliar.custo(chamadas, preco) == pytest.approx(0.6 + 0.04 + 1.0)


def test_o_medidor_le_o_cache_informado_pela_deepseek():
    mensagem = AIMessage(
        "ok",
        usage_metadata={"input_tokens": 100, "output_tokens": 5, "total_tokens": 105},
        response_metadata={"token_usage": {"prompt_cache_hit_tokens": 80}},
    )
    medidor = avaliar.Medidor()

    medidor.on_llm_end(
        LLMResult(generations=[[ChatGeneration(message=mensagem)]]), run_id=uuid4()
    )

    assert medidor.chamadas[0]["cache"] == 80


def test_o_medidor_conta_uma_vez_o_agente_com_o_nome_do_no(monkeypatch):
    relogio = iter([10.0, 14.0])
    monkeypatch.setattr(avaliar.time, "perf_counter", lambda: next(relogio))
    medidor = avaliar.Medidor()
    no, interno = uuid4(), uuid4()
    metadados = {"langgraph_checkpoint_ns": "inventario:abc"}

    for execucao in (no, interno):
        medidor.on_chain_start(
            {}, {}, run_id=execucao, metadata=metadados, name="inventario"
        )
    for execucao in (interno, no):
        medidor.on_chain_end({}, run_id=execucao)

    assert medidor.tempos == {"inventario": 4.0}


def test_o_medidor_atribui_chamadas_tools_e_erros_ao_agente(abrir_conexao):
    supervisor = ModeloFalso(decisoes=[Decisao(etapas=["inventario"])])
    especialista = ModeloFalso(
        respostas=[
            chamada("consultar_despensa"),
            chamada("remover_item", item_id=999),
            AIMessage("Não achei."),
        ]
    )
    grafo = criar_supervisor(
        supervisor,
        criar_agente_de_inventario(especialista, abrir_conexao),
        AgenteFalso("-"),
    )
    medidor = avaliar.Medidor()

    conversar(grafo, "tira o leite", "m1", usuario_id=USUARIO, callbacks=(medidor,))

    assert [c["agente"] for c in medidor.chamadas] == ["inventario"] * 3
    assert medidor.tools == [
        {"nome": "consultar_despensa", "erro": False},
        {"nome": "remover_item", "erro": True},
    ]
    assert set(medidor.tempos) == {"supervisor", "inventario"}


def test_a_despensa_da_avaliacao_fica_no_esquema_proprio(conexao, monkeypatch):
    # Como no banco real: a extensão fica no public, visível aos outros esquemas.
    conexao.execute("ALTER EXTENSION pg_trgm SET SCHEMA public")
    monkeypatch.setattr(avaliar, "ESQUEMA", "teste_avaliacao")
    url = preparar_esquema(os.environ["TEST_DATABASE_URL"], avaliar.ESQUEMA, False)
    monkeypatch.setenv("DATABASE_URL", url)
    ovos = {"nome": "ovos", "quantidade": 6, "unidade": "UN"}

    avaliar.repor_despensa([ovos])
    avaliar.repor_despensa([ovos])

    assert avaliar.ler_despensa() == [("ovos", 6)]
    assert conexao.execute("SELECT count(*) FROM itens_despensa").fetchone()[0] == 0
    conexao.execute("DROP SCHEMA teste_avaliacao CASCADE")


def test_as_conversas_novas_nao_repetem_as_do_conjunto_original():
    originais = json.loads((avaliar.PASTA / "conversas.json").read_text("utf-8"))
    novas = json.loads((avaliar.PASTA / "conversas_novas.json").read_text("utf-8"))
    mensagens = {c["mensagem"] for c in originais["conversas"]}
    ids = {c["id"] for c in originais["conversas"]}

    assert len(novas["conversas"]) == 15
    assert not mensagens & {c["mensagem"] for c in novas["conversas"]}
    assert not ids & {c["id"] for c in novas["conversas"]}
