import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from fastapi import Request
from pydantic import ValidationError

from app.erros import ErroDeApi
from app.modelos import NotaLida

registro = logging.getLogger(__name__)

TIPOS_DE_IMAGEM = {"image/jpeg", "image/png", "image/webp"}
VARIAVEL_DA_REVISAO = "OCR_REVISAO"
VARIAVEL_DA_PASTA = "OCR_PASTA_DOS_PESOS"
PASTA_PADRAO = "pesos-ocr"
TOKEN_DESCONHECIDO = "<unk>"


class ImagemIlegivel(Exception):
    pass


@dataclass(frozen=True)
class ResultadoDoOcr:
    nota: dict | None
    motivo_da_invalidez: str | None
    segundos: float


class ServicoDeOcr(Protocol):
    def ler(self, conteudo: bytes) -> ResultadoDoOcr: ...


def carregar_servico_de_ocr() -> ServicoDeOcr | None:
    revisao = os.getenv(VARIAVEL_DA_REVISAO)
    if not revisao:
        return None
    from app.servicos.ocr_donut import ServicoDonut

    pasta = Path(os.getenv(VARIAVEL_DA_PASTA, PASTA_PADRAO))
    return ServicoDonut.carregar(revisao, pasta)


def obter_servico_de_ocr(request: Request) -> ServicoDeOcr | None:
    return getattr(request.app.state, "ocr", None)


def exigir_imagem(tipo: str | None) -> None:
    if tipo not in TIPOS_DE_IMAGEM:
        raise ErroDeApi(415, "tipo_nao_aceito", "Envie a foto como JPEG, PNG ou WebP.")


def _sem_token_desconhecido(item: dict) -> dict:
    descricao = item.get("descricao")
    if descricao is None:
        return item
    limpa = " ".join(descricao.replace(TOKEN_DESCONHECIDO, " ").split())
    return {**item, "descricao": limpa or None}


def ler_nota(servico: ServicoDeOcr | None, conteudo: bytes) -> tuple[NotaLida, float]:
    if servico is None:
        raise ErroDeApi(
            501,
            "nao_implementado",
            "O OCR não está carregado; defina OCR_REVISAO ou use MOCK=1.",
        )
    try:
        resultado = servico.ler(conteudo)
    except ImagemIlegivel as erro:
        raise ErroDeApi(422, "imagem_invalida", str(erro)) from erro
    if resultado.nota is None:
        registro.warning("OCR sem nota válida: %s", resultado.motivo_da_invalidez)
        raise ErroDeApi(
            422,
            "nota_ilegivel",
            f"Não foi possível ler a nota: {resultado.motivo_da_invalidez}.",
        )
    itens = [_sem_token_desconhecido(item) for item in resultado.nota["itens"]]
    nota = {**resultado.nota, "itens": itens}
    try:
        return NotaLida.model_validate(nota), resultado.segundos
    except ValidationError as erro:
        # Leitura que não cabe no modelo (ex.: quantidade fora da precisão aceita)
        # é nota ilegível, não erro do servidor.
        registro.warning("OCR com valores fora do modelo: %s", erro)
        raise ErroDeApi(
            422,
            "nota_ilegivel",
            "Não foi possível ler a nota: algum item veio com valor fora do possível.",
        ) from erro
