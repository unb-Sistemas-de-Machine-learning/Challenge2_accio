import json
from dataclasses import asdict, dataclass
from pathlib import Path

ARQUIVO_DA_ENTRADA = "entrada.json"
DIVISOR_DO_ENCODER = 32


@dataclass(frozen=True)
class Entrada:
    altura: int = 1280
    largura: int = 960

    def __post_init__(self) -> None:
        for nome, valor in asdict(self).items():
            if valor <= 0 or valor % DIVISOR_DO_ENCODER:
                raise ValueError(
                    f"{nome} deve ser positiva e múltipla de {DIVISOR_DO_ENCODER}: {valor}"
                )

    @property
    def tamanho(self) -> dict[str, int]:
        return {"height": self.altura, "width": self.largura}


ENTRADA_PADRAO = Entrada()


def gravar_entrada(pasta: Path, entrada: Entrada) -> None:
    (pasta / ARQUIVO_DA_ENTRADA).write_text(
        json.dumps(asdict(entrada)), encoding="utf-8"
    )


def ler_entrada(pasta: Path) -> Entrada:
    arquivo = pasta / ARQUIVO_DA_ENTRADA
    if not arquivo.is_file():
        return ENTRADA_PADRAO
    return Entrada(**json.loads(arquivo.read_text(encoding="utf-8")))
