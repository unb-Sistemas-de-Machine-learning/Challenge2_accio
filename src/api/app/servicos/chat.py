import logging
import os
from typing import Protocol
from uuid import UUID, uuid4

from fastapi import Request
from pydantic import ValidationError

from app.erros import ErroDeApi
from app.modelos import PedidoDeChat, ReceitaCitada, RespostaDeChat

registro = logging.getLogger(__name__)

VARIAVEL_DOS_AGENTES = "AGENTES_LIGADOS"


class ServicoDeChat(Protocol):
    def responder(
        self, mensagem: str, conversa_id: str, usuario_id: UUID, perfil: str
    ) -> dict: ...


def carregar_servico_de_chat() -> ServicoDeChat | None:
    if os.getenv(VARIAVEL_DOS_AGENTES) != "1":
        return None
    from agentes.servico_de_chat import ServicoDeChat as ServicoDosAgentes

    return ServicoDosAgentes.carregar()


def obter_servico_de_chat(request: Request) -> ServicoDeChat | None:
    return getattr(request.app.state, "chat", None)


def _receitas_validas(receitas: list[dict]) -> list[ReceitaCitada]:
    validas = []
    for receita in receitas:
        try:
            validas.append(ReceitaCitada.model_validate(receita))
        except ValidationError:
            registro.warning("receita %s fora do contrato", receita.get("id"))
    return validas


def responder(
    servico: ServicoDeChat | None, pedido: PedidoDeChat, usuario_id: UUID
) -> RespostaDeChat:
    if servico is None:
        raise ErroDeApi(
            501,
            "nao_implementado",
            f"O chat não está carregado; defina {VARIAVEL_DOS_AGENTES}=1 ou use MOCK=1.",
        )
    conversa_id = pedido.conversa_id or f"c-{uuid4().hex[:8]}"
    saida = servico.responder(
        pedido.mensagem, conversa_id, usuario_id, pedido.perfil.value
    )
    return RespostaDeChat(
        conversa_id=conversa_id,
        resposta=saida["resposta"],
        receitas_citadas=_receitas_validas(saida["receitas_citadas"]),
    )
