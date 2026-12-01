import os
from pathlib import Path

import psycopg

PASTA_DE_MIGRACOES = Path(__file__).resolve().parents[1] / "migrations"
TABELA_DE_CONTROLE = "migracoes_aplicadas"


def aplicar_migracoes(
    conexao: psycopg.Connection, pasta: Path = PASTA_DE_MIGRACOES
) -> list[str]:
    with conexao.transaction():
        conexao.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {TABELA_DE_CONTROLE} (
                arquivo TEXT PRIMARY KEY,
                aplicada_em TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
        conexao.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
        ja_aplicadas = {
            linha[0]
            for linha in conexao.execute(
                f"SELECT arquivo FROM {TABELA_DE_CONTROLE}"
            ).fetchall()
        }
        novas = [a for a in sorted(pasta.glob("*.sql")) if a.name not in ja_aplicadas]
        for arquivo in novas:
            conexao.execute(arquivo.read_text(encoding="utf-8"))
            conexao.execute(
                f"INSERT INTO {TABELA_DE_CONTROLE} (arquivo) VALUES (%s)",
                (arquivo.name,),
            )
    return [arquivo.name for arquivo in novas]


if __name__ == "__main__":
    with psycopg.connect(os.environ["DATABASE_URL"]) as conexao:
        aplicadas = aplicar_migracoes(conexao)
    print("Aplicadas:", ", ".join(aplicadas) if aplicadas else "nenhuma (já em dia)")
