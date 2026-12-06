from typing import Annotated

from fastapi import APIRouter, Depends, File, Response, UploadFile

from app.erros import RESPOSTAS_DE_ERRO
from app.mock import exemplo, modo_mock
from app.modelos import NotaLida
from app.seguranca import UsuarioAtual
from app.servicos.ocr import (
    ServicoDeOcr,
    exigir_imagem,
    ler_nota,
    obter_servico_de_ocr,
)

router = APIRouter(prefix="/ocr", tags=["ocr"])

CABECALHO_DO_TEMPO = "X-Tempo-Do-Ocr-Segundos"


@router.post("", response_model=NotaLida, responses=RESPOSTAS_DE_ERRO)
def ler_imagem(
    imagem: Annotated[UploadFile, File(description="Foto da nota (JPEG, PNG ou WebP)")],
    response: Response,
    servico: Annotated[ServicoDeOcr | None, Depends(obter_servico_de_ocr)],
    usuario_id: UsuarioAtual,
) -> NotaLida:
    """Só lê a imagem e devolve o JSON do OCR. Não grava nada; serve para testes.

    A resposta traz o tempo da leitura no cabeçalho `X-Tempo-Do-Ocr-Segundos`.
    """
    exigir_imagem(imagem.content_type)
    if modo_mock():
        return exemplo(NotaLida)
    nota, segundos = ler_nota(servico, imagem.file.read())
    response.headers[CABECALHO_DO_TEMPO] = f"{segundos:.2f}"
    return nota
