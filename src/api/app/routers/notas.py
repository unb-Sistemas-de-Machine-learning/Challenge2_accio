from typing import Annotated

from fastapi import APIRouter, File, UploadFile

from app.erros import RESPOSTAS_DE_ERRO, ErroDeApi
from app.mock import exemplo, exigir_mock
from app.modelos import (
    ConfirmacaoDeNota,
    NotaConfirmada,
    NotaDescartada,
    RascunhoDeNota,
    StatusDaNota,
)

router = APIRouter(prefix="/notas", tags=["notas"])

TIPOS_DE_IMAGEM = {"image/jpeg", "image/png", "image/webp"}


@router.post(
    "", response_model=RascunhoDeNota, status_code=201, responses=RESPOSTAS_DE_ERRO
)
def enviar_nota(
    imagem: Annotated[UploadFile, File(description="Foto da nota (JPEG, PNG ou WebP)")],
) -> RascunhoDeNota:
    """Lê a nota com o OCR e cria um rascunho. Nada entra na despensa ainda."""
    exigir_mock("O envio de nota")
    if imagem.content_type not in TIPOS_DE_IMAGEM:
        raise ErroDeApi(415, "tipo_nao_aceito", "Envie a foto como JPEG, PNG ou WebP.")
    return exemplo(RascunhoDeNota)


@router.get("/{nota_id}", response_model=RascunhoDeNota, responses=RESPOSTAS_DE_ERRO)
def consultar_nota(nota_id: int) -> RascunhoDeNota:
    exigir_mock("A consulta de nota")
    return exemplo(RascunhoDeNota).model_copy(update={"nota_id": nota_id})


@router.post(
    "/{nota_id}/confirmar",
    response_model=NotaConfirmada,
    responses=RESPOSTAS_DE_ERRO,
)
def confirmar_nota(nota_id: int, confirmacao: ConfirmacaoDeNota) -> NotaConfirmada:
    """Grava os itens finais na despensa e registra o que o usuário corrigiu."""
    exigir_mock("A confirmação de nota")
    return exemplo(NotaConfirmada).model_copy(update={"nota_id": nota_id})


@router.post(
    "/{nota_id}/descartar",
    response_model=NotaDescartada,
    responses=RESPOSTAS_DE_ERRO,
)
def descartar_nota(nota_id: int) -> NotaDescartada:
    exigir_mock("O descarte de nota")
    return NotaDescartada(nota_id=nota_id, status=StatusDaNota.DESCARTADA)
