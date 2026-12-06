import csv
import os
import sys
from pathlib import Path

import psycopg

TAMANHO = 30
ARQUIVO = (
    Path(__file__).resolve().parents[1] / "avaliacao" / "amostra_classificacao.csv"
)
COLUNAS_SORTEADAS = (
    "titulo",
    "ingredientes",
    "culinaria",
    "categoria",
    "tempo_min",
    "porcoes",
)
CRITERIOS = (
    "culinaria_correta",
    "categoria_correta",
    "tempo_plausivel",
    "porcoes_plausiveis",
)
COLUNAS = COLUNAS_SORTEADAS + CRITERIOS + ("observacao",)

SORTEIO = """
    SELECT titulo, ner_texto, culinaria, categoria, tempo_min, porcoes
    FROM receitas
    WHERE culinaria IS NOT NULL
    ORDER BY md5(hash)
    LIMIT %s
"""


def sortear_amostra(conexao: psycopg.Connection, tamanho: int = TAMANHO) -> list[dict]:
    return [
        dict(zip(COLUNAS_SORTEADAS, linha, strict=True))
        | dict.fromkeys(CRITERIOS + ("observacao",), "")
        for linha in conexao.execute(SORTEIO, (tamanho,))
    ]


def escrever(amostra: list[dict], caminho: Path) -> None:
    with caminho.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, COLUNAS)
        escritor.writeheader()
        escritor.writerows(amostra)


def acuracia(caminho: Path) -> dict[str, float]:
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo))
    resultado = {}
    for coluna in CRITERIOS:
        respostas = [linha[coluna].strip().lower() for linha in linhas]
        if any(r not in ("sim", "nao") for r in respostas):
            raise ValueError(f"{coluna}: preencha sim ou nao em todas as linhas")
        resultado[coluna] = respostas.count("sim") / len(respostas)
    return resultado


if __name__ == "__main__":
    if sys.argv[1:] == ["acuracia"]:
        print(acuracia(ARQUIVO))
    else:
        with psycopg.connect(os.environ["DATABASE_URL"]) as conexao:
            escrever(sortear_amostra(conexao), ARQUIVO)
        print(ARQUIVO)
