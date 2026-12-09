from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends

from app.database import obter_conexao_de_conta
from app.erros import RESPOSTAS_DE_ERRO
from app.mock import exemplo, modo_mock
from app.modelos import HistoricoDoChat, PedidoDeChat, Perfil, RespostaDeChat
from app.seguranca import UsuarioAtual
from app.servicos import historico_chat
from app.servicos.chat import ServicoDeChat, obter_servico_de_chat, responder

router = APIRouter(prefix="/chat", tags=["chat"])
ConexaoDeChat = Annotated[psycopg.Connection, Depends(obter_conexao_de_conta)]


@router.get(
    "/historico",
    response_model=HistoricoDoChat,
    responses=RESPOSTAS_DE_ERRO,
)
def carregar_historico(
    conexao: ConexaoDeChat, usuario_id: UsuarioAtual
) -> HistoricoDoChat:
    return historico_chat.obter_historico(conexao, usuario_id)


@router.post("", response_model=RespostaDeChat, responses=RESPOSTAS_DE_ERRO)
def conversar(
    pedido: PedidoDeChat,
    conexao: ConexaoDeChat,
    usuario_id: UsuarioAtual,
    servico: Annotated[ServicoDeChat | None, Depends(obter_servico_de_chat)],
) -> RespostaDeChat:
    """Uma mensagem do usuário ao supervisor. Resposta síncrona, sem streaming.

    Mantém uma conversa contínua, separada por usuário."""
    if not pedido.salvar_historico:
        if modo_mock():
            return exemplo(RespostaDeChat).model_copy(
                update={"conversa_id": pedido.conversa_id or "c-7f3a"}
            )
        return responder(servico, pedido, usuario_id)
    if servico is None and not modo_mock():
        return responder(servico, pedido, usuario_id)

    conversa_id = historico_chat.obter_id_da_conversa(
        conexao, usuario_id, pedido.conversa_id
    )
    pedido = pedido.model_copy(update={"conversa_id": conversa_id})
    if modo_mock():
        resposta = exemplo(RespostaDeChat).model_copy(
            update={"conversa_id": conversa_id}
        )
    else:
        resposta = responder(servico, pedido, usuario_id)

    historico_chat.salvar_turno(
        conexao,
        usuario_id,
        conversa_id,
        pedido.texto_exibido
        or ("Foto da nota" if pedido.imagem_base64 else pedido.mensagem),
        resposta,
        pedido.perfil == Perfil.NUTRICAO and resposta.rascunho_nota_id is None,
    )
    return resposta
