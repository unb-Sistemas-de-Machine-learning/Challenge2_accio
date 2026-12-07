from langchain.agents import create_agent
from langchain.agents.middleware import (
    ModelCallLimitMiddleware,
    ModelRequest,
    dynamic_prompt,
)
from langchain_core.language_models import BaseChatModel

from agentes.banco import AbrirConexao
from agentes.ferramentas.inventario import criar_ferramentas_de_inventario
from agentes.prompts import carregar_prompt, preencher

NOME = "inventario"
CHAMADAS_AO_MODELO_POR_TURNO = 8


def criar_agente_de_inventario(modelo: BaseChatModel, abrir_conexao: AbrirConexao):
    prompt, versao = carregar_prompt(NOME)

    @dynamic_prompt
    def prompt_do_dia(_: ModelRequest) -> str:
        return preencher(prompt)

    agente = create_agent(
        modelo,
        criar_ferramentas_de_inventario(abrir_conexao),
        middleware=[
            prompt_do_dia,
            ModelCallLimitMiddleware(run_limit=CHAMADAS_AO_MODELO_POR_TURNO),
        ],
        name=NOME,
    )
    agente.versao_do_prompt = versao
    return agente
