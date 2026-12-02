from langchain.agents import create_agent
from langchain.agents.middleware import ModelRequest, dynamic_prompt
from langchain_core.language_models import BaseChatModel
from receitas.embeddings import Codificador

from agentes.banco import AbrirConexao
from agentes.ferramentas.inventario import criar_consulta_da_despensa
from agentes.ferramentas.receitas import criar_ferramentas_de_receitas
from agentes.prompts import carregar_prompt, preencher

NOME = "receitas"


def criar_agente_de_receitas(
    modelo: BaseChatModel, abrir_conexao: AbrirConexao, codificar: Codificador
):
    prompt, versao = carregar_prompt(NOME)

    @dynamic_prompt
    def prompt_do_dia(_: ModelRequest) -> str:
        return preencher(prompt)

    agente = create_agent(
        modelo,
        [
            criar_consulta_da_despensa(abrir_conexao),
            *criar_ferramentas_de_receitas(abrir_conexao, codificar),
        ],
        middleware=[prompt_do_dia],
        name=NOME,
    )
    agente.versao_do_prompt = versao
    return agente
