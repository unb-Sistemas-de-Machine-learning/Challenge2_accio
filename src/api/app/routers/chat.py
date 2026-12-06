from fastapi import APIRouter

from app.erros import RESPOSTAS_DE_ERRO
from app.mock import exemplo, exigir_mock
from app.modelos import PedidoDeChat, RespostaDeChat
from app.seguranca import UsuarioAtual

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=RespostaDeChat, responses=RESPOSTAS_DE_ERRO)
def conversar(pedido: PedidoDeChat, usuario_id: UsuarioAtual) -> RespostaDeChat:
    """Uma mensagem do usuário ao supervisor. Resposta síncrona, sem streaming."""
    exigir_mock("O chat")
    return exemplo(RespostaDeChat).model_copy(
        update={"conversa_id": pedido.conversa_id or "c-7f3a"}
    )
