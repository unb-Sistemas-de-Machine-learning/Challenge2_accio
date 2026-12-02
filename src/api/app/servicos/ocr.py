import os
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

VARIAVEL_DA_REVISAO = "OCR_REVISAO"
VARIAVEL_DA_PASTA = "OCR_PASTA_DOS_PESOS"
PASTA_PADRAO = "pesos-ocr"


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
