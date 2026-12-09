import pytest
from conftest import USUARIO
from falsos import AgenteFalso, ModeloFalso, chamada
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from agentes.inventario import SEM_ALTERACAO, criar_agente_de_inventario
from agentes.prompts import carregar_prompt
from agentes.receitas import RespostaDeReceitas
from agentes.supervisor import (
    RESPOSTA_DE_FALHA,
    RESPOSTA_NO_LIMITE,
    RESPOSTA_VAZIA,
    Decisao,
    conversar,
    criar_supervisor,
)


def montar(*decisoes):
    modelo = ModeloFalso(decisoes=list(decisoes))
    inventario = AgenteFalso("Anotei na despensa.")
    receitas = AgenteFalso("Sugiro um omelete.")
    return criar_supervisor(modelo, inventario, receitas), modelo, inventario, receitas


def test_o_prompt_declara_a_versao():
    texto, versao = carregar_prompt("supervisor")

    assert versao == "supervisor-v3"
    assert "etapas" in texto


@pytest.mark.parametrize(
    ("decisao", "rota", "resposta"),
    [
        (Decisao(etapas=["inventario"]), ["inventario"], "Anotei na despensa."),
        (Decisao(etapas=["receitas"]), ["receitas"], "Sugiro um omelete."),
        (
            Decisao(etapas=["inventario", "receitas"]),
            ["inventario", "receitas"],
            f"{SEM_ALTERACAO}\n\nSugiro um omelete.",
        ),
    ],
)
def test_o_plano_do_supervisor_define_quem_atua_e_em_que_ordem(decisao, rota, resposta):
    grafo, *_ = montar(decisao)

    saida = conversar(grafo, "qualquer pedido", "c1")

    assert saida["rota"] == rota
    assert saida["resposta"] == resposta


def test_sem_especialista_o_supervisor_responde_sozinho():
    grafo, _, inventario, receitas = montar(
        Decisao(etapas=[], resposta="Cuido só de despensa e receitas.")
    )

    saida = conversar(grafo, "qual a capital da França?", "c1")

    assert saida["resposta"] == "Cuido só de despensa e receitas."
    assert saida["rota"] == []
    assert inventario.recebido == [] and receitas.recebido == []


def test_decisao_vazia_cai_numa_pergunta_em_vez_de_quebrar():
    grafo, *_ = montar(Decisao())

    saida = conversar(grafo, "hmm", "c1")

    assert "reformular" in saida["resposta"]


def test_o_segundo_especialista_ve_o_que_o_primeiro_respondeu():
    grafo, _, _, receitas = montar(Decisao(etapas=["inventario", "receitas"]))

    conversar(grafo, "comprei ovos, o que faço?", "c1")

    textos = [m.content for m in receitas.recebido[0]]
    assert textos == ["comprei ovos, o que faço?", SEM_ALTERACAO]


def test_no_pedido_misto_o_inventario_nao_afirma_o_que_nao_fez():
    grafo, *_ = montar(Decisao(etapas=["inventario", "receitas"]))

    saida = conversar(grafo, "trouxe batata, o que preparo?", "c1")

    assert saida["resposta"] == f"{SEM_ALTERACAO}\n\nSugiro um omelete."


def test_no_pedido_misto_o_texto_vem_do_que_as_ferramentas_fizeram(
    abrir_conexao, conexao
):
    leite, ovos = (
        conexao.execute(
            "INSERT INTO itens_despensa (nome, quantidade, unidade, origem, usuario_id)"
            " VALUES (%s, %s, %s, 'manual', %s) RETURNING id",
            (nome, quantidade, unidade, USUARIO),
        ).fetchone()[0]
        for nome, quantidade, unidade in (("leite", 2, "L"), ("ovos", 6, "UN"))
    )
    especialista = ModeloFalso(
        respostas=[
            chamada("consultar_despensa"),
            chamada("atualizar_item", item_id=leite, quantidade=1.5),
            chamada("remover_item", item_id=ovos),
            chamada("adicionar_item", nome="café", quantidade=1, unidade="PCT"),
            chamada("remover_item", item_id=999),
            AIMessage("Feito! Que tal um estrogonofe?"),
        ]
    )
    grafo = criar_supervisor(
        ModeloFalso(decisoes=[Decisao(etapas=["inventario", "receitas"])]),
        criar_agente_de_inventario(especialista, abrir_conexao),
        AgenteFalso("Sugiro um omelete."),
    )

    saida = conversar(grafo, "usei e comprei coisas", "c1", usuario_id=USUARIO)

    assert saida["resposta"] == (
        "Atualizei leite: agora 1,5 L. Removi ovos da despensa. "
        "Adicionei café: 1 pct.\n\nSugiro um omelete."
    )


def test_a_conversa_continua_na_mesma_thread_e_nao_vaza_para_outra():
    grafo, modelo, *_ = montar(
        Decisao(etapas=["receitas"]),
        Decisao(etapas=["receitas"]),
        Decisao(etapas=["receitas"]),
    )

    conversar(grafo, "algo com ovos", "c1")
    conversar(grafo, "e como faço?", "c1")
    conversar(grafo, "oi", "c2")

    vistas = [[m.content for m in entrada[1:]] for entrada in modelo.recebido]
    assert vistas[1] == ["algo com ovos", "Sugiro um omelete.", "e como faço?"]
    assert vistas[2] == ["oi"]


def test_so_a_resposta_final_do_especialista_entra_no_historico(abrir_conexao):
    especialista = ModeloFalso(
        respostas=[
            chamada("consultar_despensa"),
            AIMessage(content="Você não tem nada."),
        ]
    )
    inventario = criar_agente_de_inventario(especialista, abrir_conexao)
    modelo = ModeloFalso(decisoes=[Decisao(etapas=["inventario"])])
    grafo = criar_supervisor(modelo, inventario, AgenteFalso("-"))

    saida = conversar(grafo, "o que tenho?", "c1", usuario_id=USUARIO)

    mensagens = saida["estado"]["messages"]
    assert not any(isinstance(m, ToolMessage) for m in mensagens)
    assert [type(m) for m in mensagens] == [HumanMessage, AIMessage]
    assert saida["resposta"] == "Você não tem nada."


def test_a_foto_anexada_vai_ao_inventario_sem_consultar_o_roteador():
    grafo, modelo, inventario, _ = montar()

    saida = conversar(grafo, "lê essa nota pra mim", "c1", com_imagem=True)

    assert saida["rota"] == ["inventario"]
    assert modelo.recebido == []
    assert inventario.recebido[0][-1].content == (
        "[imagem anexada]\nlê essa nota pra mim"
    )


class AgenteQuebrado:
    def invoke(self, entrada):
        raise ConnectionError("banco fora do ar")


def test_falha_de_infraestrutura_vira_mensagem_amigavel_e_nao_derruba_o_turno(caplog):
    modelo = ModeloFalso(decisoes=[Decisao(etapas=["inventario"])])
    grafo = criar_supervisor(modelo, AgenteQuebrado(), AgenteFalso("-"))

    saida = conversar(grafo, "o que tenho?", "c1")

    assert saida["resposta"] == RESPOSTA_DE_FALHA
    assert saida["erro"] == "ConnectionError"
    assert "c1" in caplog.text


def test_especialista_que_estoura_o_teto_de_chamadas_vira_mensagem_amigavel():
    modelo = ModeloFalso(decisoes=[Decisao(etapas=["receitas"])])
    receitas = AgenteFalso("Model call limits exceeded: run limit (10/10)")
    grafo = criar_supervisor(modelo, AgenteFalso("-"), receitas)

    saida = conversar(grafo, "jantar com frango", "c1")

    assert saida["resposta"] == RESPOSTA_NO_LIMITE
    assert saida["receitas_citadas"] == []


def test_falha_do_llm_no_supervisor_tambem_e_tratada():
    modelo = ModeloFalso(decisoes=[])
    grafo = criar_supervisor(modelo, AgenteFalso("-"), AgenteFalso("-"))

    saida = conversar(grafo, "oi", "c1")

    assert saida["resposta"] == RESPOSTA_DE_FALHA


class Gravador(BaseCallbackHandler):
    def __init__(self):
        self.raizes = []

    def on_chain_start(self, serialized, inputs, *, run_id, parent_run_id=None, **kw):
        if parent_run_id is None:
            self.raizes.append({"nome": kw.get("name"), **(kw.get("metadata") or {})})


def test_o_turno_chega_ao_rastreador_com_sessao_tag_e_versoes_dos_prompts():
    grafo, *_ = montar(Decisao(etapas=["receitas"]), Decisao(etapas=["receitas"]))
    gravador = Gravador()

    conversar(grafo, "oi", "c9", rastreador=gravador, ambiente="demo", tags=("s2-15",))
    conversar(grafo, "e agora?", "c9", rastreador=gravador, perfil="nutricao")

    primeiro, segundo = gravador.raizes
    assert primeiro["nome"] == "turno"
    assert primeiro["langfuse_session_id"] == "c9"
    assert primeiro["langfuse_tags"] == ["demo", "perfil:pratico", "s2-15"]
    assert primeiro["versoes_dos_prompts"]["supervisor"] == "supervisor-v3"
    assert segundo["langfuse_tags"] == ["teste", "perfil:nutricao"]


def test_especialista_sem_texto_nao_devolve_resposta_vazia():
    modelo = ModeloFalso(decisoes=[Decisao(etapas=["receitas"])])
    grafo = criar_supervisor(modelo, AgenteFalso("-"), AgenteFalso(""))

    assert conversar(grafo, "oi", "c1")["resposta"] == RESPOSTA_VAZIA


def test_sem_rastreador_o_turno_roda_normalmente():
    grafo, *_ = montar(Decisao(etapas=["receitas"]))

    assert conversar(grafo, "oi", "c1")["resposta"] == "Sugiro um omelete."


def test_o_usuario_da_conversa_chega_as_tools_do_especialista(abrir_conexao, conexao):
    conexao.execute(
        "INSERT INTO itens_despensa (nome, quantidade, unidade, origem, usuario_id) "
        "VALUES ('arroz', 2, 'KG', 'manual', %s)",
        (USUARIO,),
    )
    especialista = ModeloFalso(
        respostas=[chamada("consultar_despensa"), AIMessage(content="Tem arroz.")]
    )
    grafo = criar_supervisor(
        ModeloFalso(decisoes=[Decisao(etapas=["inventario"])]),
        criar_agente_de_inventario(especialista, abrir_conexao),
        AgenteFalso("não usado"),
    )

    saida = conversar(grafo, "o que tenho?", "c1", usuario_id=USUARIO)

    consulta = next(m for m in especialista.recebido[1] if isinstance(m, ToolMessage))
    assert saida["erro"] is None
    assert "arroz" in consulta.content


def test_as_receitas_citadas_chegam_ao_turno_e_somem_no_seguinte():
    busca = ToolMessage(
        content='[{"id": 7}, {"id": 8}]', name="buscar_receitas", tool_call_id="b"
    )
    cruzamento = ToolMessage(
        content='{"receita_id": 7, "tem": ["rice"], "falta": []}',
        name="cruzar_com_despensa",
        tool_call_id="c",
    )
    receitas = AgenteFalso(
        "texto interno",
        estruturada=RespostaDeReceitas(resposta="Faça a 7.", receitas_citadas=[7, 42]),
        mensagens_extras=[busca, cruzamento],
    )
    grafo = criar_supervisor(
        ModeloFalso(
            decisoes=[Decisao(etapas=["receitas"]), Decisao(resposta="De nada!")]
        ),
        AgenteFalso("não usado"),
        receitas,
    )

    primeiro = conversar(grafo, "um jantar", "c1")
    segundo = conversar(grafo, "obrigado", "c1")

    assert primeiro["resposta"] == "Faça a 7."
    assert primeiro["receitas_citadas"] == [7]
    assert primeiro["cruzamentos"] == [{"receita_id": 7, "tem": ["rice"], "falta": []}]
    assert segundo["receitas_citadas"] == []
    assert segundo["cruzamentos"] == []
