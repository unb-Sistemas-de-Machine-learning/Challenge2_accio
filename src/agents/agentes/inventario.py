import json

from app.servicos.ocr import ServicoDeOcr
from langchain.agents import create_agent
from langchain.agents.middleware import (
    ModelCallLimitMiddleware,
    ModelRequest,
    dynamic_prompt,
)
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, ToolMessage

from agentes.banco import AbrirConexao
from agentes.ferramentas.inventario import criar_ferramentas_de_inventario
from agentes.prompts import carregar_prompt, preencher

NOME = "inventario"
CHAMADAS_AO_MODELO_POR_TURNO = 8


def rascunho_do_turno(mensagens: list[BaseMessage]) -> int | None:
    """O rascunho de nota criado neste turno, para o app abrir a revisão."""
    for mensagem in reversed(mensagens):
        if isinstance(mensagem, ToolMessage) and mensagem.name == "ler_nota":
            try:
                return json.loads(str(mensagem.content)).get("rascunho_nota_id")
            except json.JSONDecodeError:
                return None
    return None


def criar_agente_de_inventario(
    modelo: BaseChatModel,
    abrir_conexao: AbrirConexao,
    ocr: ServicoDeOcr | None = None,
):
    prompt, versao = carregar_prompt(NOME)

    @dynamic_prompt
    def prompt_do_dia(_: ModelRequest) -> str:
        return preencher(prompt)

    agente = create_agent(
        modelo,
        criar_ferramentas_de_inventario(abrir_conexao, ocr),
        middleware=[
            prompt_do_dia,
            ModelCallLimitMiddleware(run_limit=CHAMADAS_AO_MODELO_POR_TURNO),
        ],
        name=NOME,
    )
    agente.versao_do_prompt = versao
    return agente
