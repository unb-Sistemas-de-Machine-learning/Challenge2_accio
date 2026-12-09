import logging
from typing import Literal
from uuid import UUID

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from pydantic import BaseModel, Field

from agentes.inventario import rascunho_do_turno, resumo_das_alteracoes
from agentes.prompts import carregar_prompt
from agentes.receitas import cruzamentos_do_turno, receitas_citadas_validas
from agentes.usuario import PERFIL_PADRAO

NOME = "supervisor"
LIMITE_DE_PASSOS = 30
MARCA_DE_IMAGEM = "[imagem anexada]"
RESPOSTA_SEM_DECISAO = "Não entendi o pedido. Pode reformular?"
RESPOSTA_DE_FALHA = "Não consegui atender agora. Tente de novo em instantes."
RESPOSTA_VAZIA = "Não consegui montar uma resposta agora. Pode reformular a pergunta?"
RESPOSTA_NO_LIMITE = (
    "Não consegui concluir o pedido desta vez. Pode reformular, com menos restrições?"
)
MARCA_DO_LIMITE = "Model call limits exceeded"

logger = logging.getLogger(__name__)

Especialista = Literal["inventario", "receitas"]
Ambiente = Literal["teste", "demo"]


class Decisao(BaseModel):
    """O plano do supervisor para o último pedido do usuário."""

    etapas: list[Especialista] = Field(
        default_factory=list,
        description="Especialistas que devem atuar, em ordem. Vazia se nenhum se aplica.",
    )
    resposta: str | None = Field(
        default=None,
        description="Mensagem final ao usuário, só quando `etapas` está vazia.",
    )


class Estado(MessagesState):
    rota: list[str]
    etapas: list[str]
    receitas_citadas: list[int]
    cruzamentos: list[dict]
    rascunho_nota_id: int | None


def criar_supervisor(
    modelo: BaseChatModel,
    inventario,
    receitas,
    memoria: BaseCheckpointSaver | None = None,
):
    prompt, versao = carregar_prompt(NOME)
    roteador = modelo.with_structured_output(Decisao, method="function_calling")

    def supervisor(estado: Estado) -> dict:
        limpo = {"receitas_citadas": [], "cruzamentos": [], "rascunho_nota_id": None}
        # Foto tem destino único: não gasta uma chamada ao modelo para decidir.
        if str(estado["messages"][-1].content).startswith(MARCA_DE_IMAGEM):
            return {**limpo, "rota": ["inventario"], "etapas": ["inventario"]}
        decisao = roteador.invoke([SystemMessage(prompt), *estado["messages"]])
        if decisao.etapas:
            return {**limpo, "rota": decisao.etapas, "etapas": decisao.etapas}
        texto = decisao.resposta or RESPOSTA_SEM_DECISAO
        return {**limpo, "rota": [], "etapas": [], "messages": [AIMessage(texto)]}

    def como_no(agente, nome: str):
        def no(estado: Estado) -> dict:
            resultado = agente.invoke({"messages": estado["messages"]})
            saida = {"etapas": estado["etapas"][1:]}
            if rascunho := rascunho_do_turno(resultado["messages"]):
                saida["rascunho_nota_id"] = rascunho
            # No pedido misto o texto livre do Inventário inventava pratos e
            # alterações; vale só o que as ferramentas confirmaram.
            if nome == "inventario" and "receitas" in estado["rota"]:
                resumo = resumo_das_alteracoes(resultado["messages"])
                return {**saida, "messages": [AIMessage(resumo)]}
            estruturada = resultado.get("structured_response")
            if estruturada is None:
                ultima = resultado["messages"][-1]
                if str(ultima.content).startswith(MARCA_DO_LIMITE):
                    logger.warning("especialista atingiu o limite: %s", ultima.content)
                    ultima = AIMessage(RESPOSTA_NO_LIMITE)
                return {**saida, "messages": [ultima]}
            citadas = receitas_citadas_validas(estruturada, resultado["messages"])
            return {
                **saida,
                "messages": [AIMessage(estruturada.resposta)],
                "receitas_citadas": citadas,
                "cruzamentos": cruzamentos_do_turno(resultado["messages"], citadas),
            }

        return no

    def proxima_etapa(estado: Estado) -> str:
        return estado["etapas"][0] if estado["etapas"] else END

    grafo = StateGraph(Estado)
    grafo.add_node("supervisor", supervisor)
    grafo.add_node("inventario", como_no(inventario, "inventario"))
    grafo.add_node("receitas", como_no(receitas, "receitas"))
    grafo.add_edge(START, "supervisor")
    destinos = {"inventario": "inventario", "receitas": "receitas", END: END}
    for origem in ("supervisor", "inventario", "receitas"):
        grafo.add_conditional_edges(origem, proxima_etapa, destinos)

    compilado = grafo.compile(checkpointer=memoria or MemorySaver())
    compilado.versao_do_prompt = versao
    compilado.versoes_dos_prompts = {
        "supervisor": versao,
        "inventario": getattr(inventario, "versao_do_prompt", None),
        "receitas": getattr(receitas, "versao_do_prompt", None),
        **getattr(receitas, "versoes_dos_perfis", {}),
    }
    return compilado


def conversar(
    grafo,
    texto: str,
    conversa_id: str,
    com_imagem: bool = False,
    rastreador=None,
    ambiente: Ambiente = "teste",
    tags: tuple[str, ...] = (),
    callbacks: tuple = (),
    usuario_id: UUID | str | None = None,
    perfil: str = PERFIL_PADRAO,
    imagem: bytes | None = None,
) -> dict:
    """Um turno da conversa: devolve a resposta, a rota seguida e o estado.

    Com `rastreador` (CallbackHandler do LangFuse), o turno vira um traço na
    sessão `conversa_id`, com a tag do `ambiente` ("teste" ou "demo").
    `usuario_id` e `imagem` chegam às tools pela configuração, fora do alcance
    do modelo; os bytes da foto também não entram na memória nem no rastreio."""
    if com_imagem or imagem is not None:
        texto = f"{MARCA_DE_IMAGEM}\n{texto}"
    config = {
        "configurable": {
            "thread_id": conversa_id,
            "usuario_id": usuario_id,
            "perfil": perfil,
            "imagem": imagem,
        },
        "recursion_limit": LIMITE_DE_PASSOS,
        "run_name": "turno",
        "callbacks": [*([rastreador] if rastreador else []), *callbacks],
        "metadata": {
            "langfuse_session_id": conversa_id,
            "langfuse_tags": [ambiente, f"perfil:{perfil}", *tags],
            "versoes_dos_prompts": getattr(grafo, "versoes_dos_prompts", {}),
        },
    }
    try:
        estado = grafo.invoke({"messages": [HumanMessage(texto)]}, config)
    except Exception as erro:
        logger.exception("falha no turno da conversa %s", conversa_id)
        return {
            "resposta": RESPOSTA_DE_FALHA,
            "rota": [],
            "receitas_citadas": [],
            "cruzamentos": [],
            "rascunho_nota_id": None,
            "estado": None,
            "erro": type(erro).__name__,
        }
    do_turno = []
    for mensagem in reversed(estado["messages"]):
        if isinstance(mensagem, HumanMessage):
            break
        if (
            isinstance(mensagem, AIMessage)
            and isinstance(mensagem.content, str)
            and mensagem.content
        ):
            do_turno.append(mensagem.content)
    return {
        "resposta": "\n\n".join(reversed(do_turno)) or RESPOSTA_VAZIA,
        "rota": estado["rota"],
        "receitas_citadas": estado.get("receitas_citadas", []),
        "cruzamentos": estado.get("cruzamentos", []),
        "rascunho_nota_id": estado.get("rascunho_nota_id"),
        "estado": estado,
        "erro": None,
    }
