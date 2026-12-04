import hashlib
import shutil
import urllib.request
import zipfile
from pathlib import Path

URL = "https://drive.google.com/uc?id=1PGH5H_oW7wUvMw_5xaXvbEN7DFll-wDX"
SHA256 = "01253c8f4f1ab03734456cc5d2601dd196b74775de3ba4faa12708df36004e7e"
ARQUIVO_NO_PACOTE = "recipe_nlg_lite/all_data.csv"
DESTINO = Path(__file__).resolve().parents[3] / "data" / "raw" / "recipe_nlg_lite"
TIMEOUT_SEGUNDOS = 120


def sha256_do_arquivo(caminho: Path) -> str:
    with caminho.open("rb") as arquivo:
        return hashlib.file_digest(arquivo, "sha256").hexdigest()


def baixar_pacote(url: str, pacote: Path, sha256_esperado: str) -> None:
    if pacote.exists() and sha256_do_arquivo(pacote) == sha256_esperado:
        return
    pacote.parent.mkdir(parents=True, exist_ok=True)
    parcial = pacote.with_suffix(".parcial")
    with (
        urllib.request.urlopen(url, timeout=TIMEOUT_SEGUNDOS) as resposta,
        parcial.open("wb") as saida,
    ):
        shutil.copyfileobj(resposta, saida)
    obtido = sha256_do_arquivo(parcial)
    if obtido != sha256_esperado:
        parcial.unlink()
        raise ValueError(f"Hash diferente do esperado: {obtido}")
    parcial.replace(pacote)


def extrair_receitas(pacote: Path, destino: Path) -> Path:
    csv_receitas = destino / Path(ARQUIVO_NO_PACOTE).name
    with (
        zipfile.ZipFile(pacote) as zip_receitas,
        zip_receitas.open(ARQUIVO_NO_PACOTE) as origem,
        csv_receitas.open("wb") as saida,
    ):
        shutil.copyfileobj(origem, saida)
    return csv_receitas


def baixar_receitas(destino: Path = DESTINO) -> Path:
    pacote = destino / "recipe_nlg_lite.zip"
    baixar_pacote(URL, pacote, SHA256)
    return extrair_receitas(pacote, destino)


if __name__ == "__main__":
    print(baixar_receitas())
