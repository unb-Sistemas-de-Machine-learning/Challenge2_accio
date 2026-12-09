import json
import re

from langchain.agents import create_agent
from langchain.agents.middleware import (
    ModelCallLimitMiddleware,
    ModelRequest,
    ToolCallLimitMiddleware,
    dynamic_prompt,
)
from langchain.agents.structured_output import ToolStrategy
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, ToolMessage
from langgraph.config import get_config
from pydantic import BaseModel, Field
from receitas.embeddings import Codificador
from receitas.rerank import Reordenador

from agentes.banco import AbrirConexao
from agentes.ferramentas.inventario import criar_consulta_da_despensa
from agentes.ferramentas.receitas import criar_ferramentas_de_receitas
from agentes.prompts import carregar_prompt, preencher
from agentes.usuario import PERFIS, perfil_da_execucao

NOME = "receitas"
MAXIMO_DE_RECEITAS = 3
CHAMADAS_AO_MODELO_POR_TURNO = 10
CHAMADAS_POR_TOOL_POR_TURNO = {"buscar_receitas": 3, "cruzar_com_despensa": 4}
ID_NA_BUSCA = re.compile(r"[\"']id[\"']:\s*(\d+)")


class RespostaDeReceitas(BaseModel):
    """Resposta final ao usuário e as receitas que ela sugere."""

    resposta: str = Field(description="Texto final ao usuário, em português do Brasil.")
    receitas_citadas: list[int] = Field(
        default_factory=list,
        description="Ids das receitas sugeridas no texto, na ordem, vindos de buscar_receitas.",
    )


def receitas_citadas_validas(
    resposta: RespostaDeReceitas, mensagens: list[BaseMessage]
) -> list[int]:
    """Só aceita ids que a busca devolveu neste turno: o modelo não cria receita."""
    encontradas = {
        int(id_)
        for mensagem in mensagens
        if isinstance(mensagem, ToolMessage) and mensagem.name == "buscar_receitas"
        for id_ in ID_NA_BUSCA.findall(str(mensagem.content))
    }
    validas = [
        id_ for id_ in dict.fromkeys(resposta.receitas_citadas) if id_ in encontradas
    ]
    return validas[:MAXIMO_DE_RECEITAS]


def cruzamentos_do_turno(
    mensagens: list[BaseMessage], receitas_citadas: list[int]
) -> list[dict]:
    """O último cruzamento com a despensa de cada receita citada, para montar a resposta."""
    por_receita = {}
    for mensagem in mensagens:
        if not (
            isinstance(mensagem, ToolMessage) and mensagem.name == "cruzar_com_despensa"
        ):
            continue
        try:
            cruzamento = json.loads(str(mensagem.content))
        except json.JSONDecodeError:
            continue
        if cruzamento.get("receita_id") in receitas_citadas:
            por_receita[cruzamento["receita_id"]] = cruzamento
    return [por_receita[id_] for id_ in receitas_citadas if id_ in por_receita]


def criar_agente_de_receitas(
    modelo: BaseChatModel,
    abrir_conexao: AbrirConexao,
    codificar: Codificador,
    reordenar: Reordenador | None = None,
):
    prompt, versao = carregar_prompt(NOME)
    perfis = {perfil: carregar_prompt(f"perfil_{perfil}") for perfil in PERFIS}

    @dynamic_prompt
    def prompt_do_dia(_: ModelRequest) -> str:
        instrucoes_do_perfil, _versao = perfis[perfil_da_execucao(get_config())]
        return f"{preencher(prompt)}\n\n{instrucoes_do_perfil}"

    agente = create_agent(
        modelo,
        [
            criar_consulta_da_despensa(abrir_conexao),
            *criar_ferramentas_de_receitas(abrir_conexao, codificar, reordenar),
        ],
        middleware=[
            prompt_do_dia,
            *(
                ToolCallLimitMiddleware(tool_name=nome, run_limit=limite)
                for nome, limite in CHAMADAS_POR_TOOL_POR_TURNO.items()
            ),
            ModelCallLimitMiddleware(run_limit=CHAMADAS_AO_MODELO_POR_TURNO),
        ],
        response_format=ToolStrategy(RespostaDeReceitas),
        name=NOME,
    )
    agente.versao_do_prompt = versao
    agente.versoes_dos_perfis = {p: v for p, (_, v) in perfis.items()}
    return agente
