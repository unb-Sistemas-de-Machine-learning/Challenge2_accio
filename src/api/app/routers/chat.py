from typing import Annotated

from fastapi import APIRouter, Depends

from app.erros import RESPOSTAS_DE_ERRO
from app.mock import exemplo, modo_mock
from app.modelos import PedidoDeChat, RespostaDeChat
from app.seguranca import UsuarioAtual
from app.servicos.chat import ServicoDeChat, obter_servico_de_chat, responder

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=RespostaDeChat, responses=RESPOSTAS_DE_ERRO)
def conversar(
    pedido: PedidoDeChat,
    usuario_id: UsuarioAtual,
    servico: Annotated[ServicoDeChat | None, Depends(obter_servico_de_chat)],
) -> RespostaDeChat:
    """Uma mensagem do usuário ao supervisor. Resposta síncrona, sem streaming.

    Sem `conversa_id`, abre uma conversa nova e devolve o id para as próximas
    mensagens. A conversa fica separada por usuário."""
    if modo_mock():
        return exemplo(RespostaDeChat).model_copy(
            update={"conversa_id": pedido.conversa_id or "c-7f3a"}
        )
    return responder(servico, pedido, usuario_id)
