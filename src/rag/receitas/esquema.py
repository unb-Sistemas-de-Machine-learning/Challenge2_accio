import os
from pathlib import Path

import psycopg

PASTA_SQL = Path(__file__).resolve().parents[1] / "sql"


def aplicar_esquema(conexao: psycopg.Connection) -> list[str]:
    arquivos = sorted(PASTA_SQL.glob("*.sql"))
    with conexao.transaction():
        for arquivo in arquivos:
            conexao.execute(arquivo.read_text(encoding="utf-8"))
    return [arquivo.name for arquivo in arquivos]


if __name__ == "__main__":
    with psycopg.connect(os.environ["DATABASE_URL"]) as conexao:
        print("Aplicados:", ", ".join(aplicar_esquema(conexao)))
