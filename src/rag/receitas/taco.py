import csv
import os
from pathlib import Path

import psycopg

from receitas.baixar import baixar_pacote
from receitas.esquema import aplicar_esquema

COMMIT = "06e466ad2f3d76064b587808b1804564b2c40f67"
URL_BASE = f"https://raw.githubusercontent.com/raulfdm/taco-api/{COMMIT}/references/csv"
ARQUIVOS = {
    "food.csv": "b74d52b2762ebe76ef3b0545c0c0a4648a7d97a9f0fea19af7df41251b48e62f",
    "nutrients.csv": "0750a00affaf3450d635a6ace0ad86d35c9a9c008da74ea0a529de36b4d40f20",
    "categories.csv": "c5e4199e12d2c06ab06c5ad0b4a8b56f352e5ec142afbf3c01e18d38fbcc39d2",
}
DESTINO = Path(__file__).resolve().parents[3] / "data" / "raw" / "taco"
NUTRIENTES = {
    "kcal": "kcal",
    "proteina_g": "protein",
    "gordura_g": "lipids",
    "carboidrato_g": "carbohydrates",
}

UPSERT = """
    INSERT INTO alimentos_nutricao (id, nome, categoria, kcal, proteina_g, gordura_g,
                                    carboidrato_g)
    VALUES (%(id)s, %(nome)s, %(categoria)s, %(kcal)s, %(proteina_g)s, %(gordura_g)s,
            %(carboidrato_g)s)
    ON CONFLICT (id) DO UPDATE
    SET nome = EXCLUDED.nome, categoria = EXCLUDED.categoria,
        kcal = coalesce(EXCLUDED.kcal, alimentos_nutricao.kcal),
        proteina_g = coalesce(EXCLUDED.proteina_g, alimentos_nutricao.proteina_g),
        gordura_g = coalesce(EXCLUDED.gordura_g, alimentos_nutricao.gordura_g),
        carboidrato_g = coalesce(EXCLUDED.carboidrato_g, alimentos_nutricao.carboidrato_g)
"""


def baixar_taco(destino: Path = DESTINO) -> Path:
    for nome, sha256 in ARQUIVOS.items():
        baixar_pacote(f"{URL_BASE}/{nome}", destino / nome, sha256)
    return destino


def ler(caminho: Path) -> list[dict[str, str]]:
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def numero(texto: str) -> float | None:
    return float(texto) if texto.strip() else None


def montar_alimentos(pasta: Path) -> list[dict]:
    categorias = {linha["id"]: linha["name"] for linha in ler(pasta / "categories.csv")}
    nutrientes = {linha["foodId"]: linha for linha in ler(pasta / "nutrients.csv")}
    alimentos = []
    for alimento in ler(pasta / "food.csv"):
        valores = nutrientes[alimento["id"]]
        alimentos.append(
            {
                "id": int(alimento["id"]),
                "nome": alimento["name"].strip(),
                "categoria": categorias[alimento["categoryId"]],
            }
            | {coluna: numero(valores[origem]) for coluna, origem in NUTRIENTES.items()}
        )
    return alimentos


def carregar_taco(conexao: psycopg.Connection, pasta: Path) -> int:
    alimentos = montar_alimentos(pasta)
    with conexao.transaction(), conexao.cursor() as cursor:
        cursor.executemany(UPSERT, alimentos)
    return len(alimentos)


if __name__ == "__main__":
    with psycopg.connect(os.environ["DATABASE_URL"]) as conexao:
        aplicar_esquema(conexao)
        print("Alimentos da TACO:", carregar_taco(conexao, baixar_taco()))
