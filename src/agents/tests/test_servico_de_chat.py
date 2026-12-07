from conftest import OUTRO_USUARIO, USUARIO
from falsos import AgenteFalso, ModeloFalso
from langchain_core.messages import HumanMessage, ToolMessage

from agentes.receitas import RespostaDeReceitas
from agentes.servico_de_chat import ServicoDeChat
from agentes.supervisor import Decisao, criar_supervisor


class MontadorFalso:
    def __init__(self):
        self.chamadas = []

    def __call__(self, receitas_citadas, cruzamentos, usuario_id, config=None):
        self.chamadas.append((receitas_citadas, cruzamentos, usuario_id))
        return [{"id": id_} for id_ in receitas_citadas]


def _servico(*decisoes, receitas=None):
    grafo = criar_supervisor(
        ModeloFalso(decisoes=list(decisoes)),
        AgenteFalso("Anotei."),
        receitas or AgenteFalso("Sugiro um omelete."),
    )
    return ServicoDeChat(grafo=grafo, montar=MontadorFalso()), grafo


def test_responde_e_monta_as_receitas_com_o_cruzamento_do_turno():
    busca = ToolMessage(content='[{"id": 7}]', name="buscar_receitas", tool_call_id="b")
    cruzamento = ToolMessage(
        content='{"receita_id": 7, "tem": ["egg"], "falta": []}',
        name="cruzar_com_despensa",
        tool_call_id="c",
    )
    receitas = AgenteFalso(
        "-",
        estruturada=RespostaDeReceitas(resposta="Faça a 7.", receitas_citadas=[7]),
        mensagens_extras=[busca, cruzamento],
    )
    servico, _ = _servico(Decisao(etapas=["receitas"]), receitas=receitas)

    saida = servico.responder("um jantar", "c1", USUARIO, "nutricao")

    assert saida == {
        "resposta": "Faça a 7.",
        "receitas_citadas": [{"id": 7}],
        "rascunho_nota_id": None,
        "erro": None,
    }
    assert servico.montar.chamadas == [
        ([7], [{"receita_id": 7, "tem": ["egg"], "falta": []}], USUARIO)
    ]


def test_a_mesma_conversa_de_usuarios_diferentes_nao_se_mistura():
    servico, grafo = _servico(
        Decisao(resposta="Oi, Ana!"), Decisao(resposta="Oi, Bia!")
    )

    servico.responder("sou a Ana", "c1", USUARIO, "pratico")
    servico.responder("sou a Bia", "c1", OUTRO_USUARIO, "pratico")

    def historico(usuario):
        config = {"configurable": {"thread_id": f"{usuario}:c1"}}
        mensagens = grafo.get_state(config).values["messages"]
        return [m.content for m in mensagens if isinstance(m, HumanMessage)]

    assert historico(USUARIO) == ["sou a Ana"]
    assert historico(OUTRO_USUARIO) == ["sou a Bia"]
