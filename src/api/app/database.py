import os

import psycopg

TIMEOUT_CONEXAO_SEGUNDOS = 3


def banco_disponivel() -> bool:
    try:
        with psycopg.connect(
            os.getenv("DATABASE_URL", ""), connect_timeout=TIMEOUT_CONEXAO_SEGUNDOS
        ) as conexao:
            conexao.execute("SELECT 1")
        return True
    except psycopg.Error:
        return False
