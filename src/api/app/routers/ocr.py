import logging
from typing import Annotated

from fastapi import APIRouter, Depends, File, Request, Response, UploadFile

from app.erros import RESPOSTAS_DE_ERRO, ErroDeApi
from app.mock import exemplo, modo_mock
from app.modelos import NotaLida
from app.routers.notas import TIPOS_DE_IMAGEM
from app.servicos.ocr import ImagemIlegivel, ServicoDeOcr

router = APIRouter(prefix="/ocr", tags=["ocr"])
registro = logging.getLogger(__name__)

CABECALHO_DO_TEMPO = "X-Tempo-Do-Ocr-Segundos"


def obter_servico_de_ocr(request: Request) -> ServicoDeOcr | None:
    return getattr(request.app.state, "ocr", None)


@router.post("", response_model=NotaLida, responses=RESPOSTAS_DE_ERRO)
def ler_nota(
    imagem: Annotated[UploadFile, File(description="Foto da nota (JPEG, PNG ou WebP)")],
    response: Response,
    servico: Annotated[ServicoDeOcr | None, Depends(obter_servico_de_ocr)],
) -> NotaLida:
    """Só lê a imagem e devolve o JSON do OCR. Não grava nada; serve para testes.

    A resposta traz o tempo da leitura no cabeçalho `X-Tempo-Do-Ocr-Segundos`.
    """
    if imagem.content_type not in TIPOS_DE_IMAGEM:
        raise ErroDeApi(415, "tipo_nao_aceito", "Envie a foto como JPEG, PNG ou WebP.")
    if modo_mock():
        return exemplo(NotaLida)
    if servico is None:
        raise ErroDeApi(
            501,
            "nao_implementado",
            "O OCR não está carregado; defina OCR_REVISAO ou use MOCK=1.",
        )
    try:
        resultado = servico.ler(imagem.file.read())
    except ImagemIlegivel as erro:
        raise ErroDeApi(422, "imagem_invalida", str(erro)) from erro
    response.headers[CABECALHO_DO_TEMPO] = f"{resultado.segundos:.2f}"
    if resultado.nota is None:
        registro.warning("OCR sem nota válida: %s", resultado.motivo_da_invalidez)
        raise ErroDeApi(
            422,
            "nota_ilegivel",
            f"Não foi possível ler a nota: {resultado.motivo_da_invalidez}.",
        )
    return NotaLida.model_validate(resultado.nota)
