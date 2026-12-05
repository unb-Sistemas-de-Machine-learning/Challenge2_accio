import csv
import os
import sys
from pathlib import Path

import psycopg

TAMANHO = 50
ARQUIVO = Path(__file__).resolve().parents[1] / "avaliacao" / "amostra_mapa_taco.csv"
COLUNAS_SORTEADAS = (
    "nome",
    "ocorrencias",
    "alimento_taco",
    "kcal_100g",
    "gramas_por_xicara",
    "gramas_por_unidade",
)
COLUNAS_DE_CONFERENCIA = ("alimento_correto", "pesos_plausiveis", "observacao")
COLUNAS = COLUNAS_SORTEADAS + COLUNAS_DE_CONFERENCIA

SORTEIO = """
    WITH itens AS (
        SELECT item->>'nome' AS nome, md5(r.id || ':' || posicao) AS ordem
        FROM receitas r,
             jsonb_array_elements(r.ingredientes) WITH ORDINALITY AS i(item, posicao)
        WHERE item->>'nome' ~ '[a-z]'
    ),
    primeiros AS (
        SELECT nome, min(ordem) AS ordem, count(*) AS ocorrencias FROM itens GROUP BY nome
    )
    SELECT p.nome, p.ocorrencias, a.nome,
           round(coalesce(a.kcal, m.kcal)), m.gramas_por_xicara, m.gramas_por_unidade
    FROM primeiros p
    JOIN mapa_ingredientes m ON m.nome = p.nome
    LEFT JOIN alimentos_nutricao a ON a.id = m.alimento_id
    ORDER BY p.ordem
    LIMIT %s
"""


def sortear_amostra(conexao: psycopg.Connection, tamanho: int = TAMANHO) -> list[dict]:
    return [
        dict(zip(COLUNAS_SORTEADAS, linha, strict=True))
        | {"alimento_taco": linha[2] or "(estimativa do LLM)"}
        | dict.fromkeys(COLUNAS_DE_CONFERENCIA, "")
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
    for coluna in ("alimento_correto", "pesos_plausiveis"):
        respostas = [linha[coluna].strip().lower() for linha in linhas]
        conferidas = [r for r in respostas if r in ("sim", "nao")]
        if len(conferidas) < len(respostas):
            raise ValueError(f"{coluna}: preencha sim ou nao em todas as linhas")
        resultado[coluna] = conferidas.count("sim") / len(conferidas)
    return resultado


if __name__ == "__main__":
    if sys.argv[1:] == ["acuracia"]:
        print(acuracia(ARQUIVO))
    else:
        with psycopg.connect(os.environ["DATABASE_URL"]) as conexao:
            escrever(sortear_amostra(conexao), ARQUIVO)
        print(ARQUIVO)
