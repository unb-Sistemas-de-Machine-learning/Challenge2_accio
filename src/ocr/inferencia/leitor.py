import io
import time
from dataclasses import dataclass
from pathlib import Path

import torch
from peft import PeftModel
from PIL import Image, UnidentifiedImageError

from gerador.esquema import Nota
from treino.donut import (
    CHECKPOINT_CORD_V2,
    Donut,
    escolher_dispositivo,
    gerar_de_pixels,
    preparar_base,
    preparar_imagem,
)
from treino.formato import (
    NotaIncompleta,
    motivo_da_invalidez,
    validar_saida,
    validar_saida_incompleta,
)
from treino.entrada import ler_entrada



class ImagemInvalida(Exception):
    pass


@dataclass(frozen=True)
class Leitura:
    nota: Nota | NotaIncompleta | None
    texto: str
    motivo_da_invalidez: str | None
    segundos: float


class LeitorDeNotas:
    def __init__(self, donut: Donut):
        self.donut = donut

    @classmethod
    def carregar(
        cls,
        adaptador: Path,
        checkpoint: str = CHECKPOINT_CORD_V2,
        dispositivo: torch.device | None = None,
    ) -> "LeitorDeNotas":
        dispositivo = dispositivo or escolher_dispositivo()
        entrada = ler_entrada(adaptador)
        base, processador, _ = preparar_base(checkpoint, entrada)
        modelo = PeftModel.from_pretrained(base, str(adaptador)).merge_and_unload()
        modelo.to(dispositivo).eval()
        return cls(Donut(modelo, processador, dispositivo, entrada))

    def ler(self, conteudo: bytes) -> Leitura:
        try:
            imagem = Image.open(io.BytesIO(conteudo))
            pixels = preparar_imagem(self.donut, imagem).unsqueeze(0)
        except (UnidentifiedImageError, OSError) as erro:
            raise ImagemInvalida("o arquivo não é uma imagem legível") from erro
        inicio = time.perf_counter()
        texto = gerar_de_pixels(self.donut, pixels)[0]
        segundos = time.perf_counter() - inicio
        nota = validar_saida(texto) or validar_saida_incompleta(texto)
        return Leitura(
            nota=nota,
            texto=texto,
            motivo_da_invalidez=None if nota else motivo_da_invalidez(texto),
            segundos=segundos,
        )
