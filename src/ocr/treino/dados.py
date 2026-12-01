import json
from dataclasses import dataclass
from pathlib import Path

ARQUIVO_DE_METADADOS = "metadata.jsonl"


@dataclass(frozen=True)
class Amostra:
    imagem: Path
    rotulo: dict


def ler_lote(pasta: Path) -> list[Amostra]:
    linhas = (pasta / ARQUIVO_DE_METADADOS).read_text(encoding="utf-8").splitlines()
    amostras = []
    for linha in linhas:
        registro = json.loads(linha)
        rotulo = json.loads(registro["ground_truth"])["gt_parse"]
        amostras.append(Amostra(pasta / registro["file_name"], rotulo))
    return amostras
