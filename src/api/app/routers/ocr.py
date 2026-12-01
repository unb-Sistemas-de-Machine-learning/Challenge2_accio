from typing import Annotated

from fastapi import APIRouter, File, UploadFile

from app.erros import RESPOSTAS_DE_ERRO, ErroDeApi
from app.mock import exemplo, exigir_mock
from app.modelos import NotaLida
from app.routers.notas import TIPOS_DE_IMAGEM

router = APIRouter(prefix="/ocr", tags=["ocr"])


@router.post("", response_model=NotaLida, responses=RESPOSTAS_DE_ERRO)
def ler_nota(
    imagem: Annotated[UploadFile, File(description="Foto da nota (JPEG, PNG ou WebP)")],
) -> NotaLida:
    """Só lê a imagem e devolve o JSON do OCR. Não grava nada; serve para testes."""
    exigir_mock("O OCR")
    if imagem.content_type not in TIPOS_DE_IMAGEM:
        raise ErroDeApi(415, "tipo_nao_aceito", "Envie a foto como JPEG, PNG ou WebP.")
    return exemplo(NotaLida)
