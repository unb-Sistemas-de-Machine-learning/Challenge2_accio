import csv
from pathlib import Path

from receitas.carga import Relatorio, ler_csv, preparar_lote

COLUNAS_ESPERADAS = (
    "uid",
    "name",
    "description",
    "link",
    "ner",
    "ingredients",
    "steps",
)
PROPORCAO_MINIMA_VALIDA = 0.8


class ErroDeFormato(ValueError):
    pass


def ler_cabecalho(caminho: Path) -> list[str]:
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        return next(csv.reader(arquivo, delimiter="\t"), [])


def verificar_colunas(colunas: list[str]) -> None:
    faltando = [coluna for coluna in COLUNAS_ESPERADAS if coluna not in colunas]
    if faltando:
        raise ErroDeFormato(
            f"faltam colunas: {', '.join(faltando)} (encontradas: {', '.join(colunas)})"
        )


def verificar_proporcao(
    relatorio: Relatorio, minimo: float = PROPORCAO_MINIMA_VALIDA
) -> None:
    if relatorio.lidas == 0:
        raise ErroDeFormato("o arquivo não tem nenhuma receita")
    validas = relatorio.lidas - sum(relatorio.descartadas.values())
    proporcao = validas / relatorio.lidas
    if proporcao < minimo:
        motivos = ", ".join(f"{m}: {n}" for m, n in relatorio.descartadas.most_common())
        raise ErroDeFormato(
            f"só {proporcao:.0%} das receitas são válidas (mínimo {minimo:.0%}); "
            f"descartes: {motivos}"
        )


def validar_arquivo(caminho: Path) -> Relatorio:
    verificar_colunas(ler_cabecalho(caminho))
    _, relatorio = preparar_lote(ler_csv(caminho))
    verificar_proporcao(relatorio)
    return relatorio
