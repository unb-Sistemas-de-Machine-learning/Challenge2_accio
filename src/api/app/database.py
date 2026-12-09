import os
from collections.abc import Iterator

import psycopg

from app.mock import modo_mock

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


def obter_conexao() -> Iterator[psycopg.Connection | None]:
    """Uma conexão por requisição: confirma ao sair e desfaz se der erro."""
    if modo_mock():
        yield None
        return
    with psycopg.connect(
        os.getenv("DATABASE_URL", ""), connect_timeout=TIMEOUT_CONEXAO_SEGUNDOS
    ) as conexao:
        yield conexao


def obter_conexao_de_conta() -> Iterator[psycopg.Connection]:
    """Conexão para cadastro, login e perfil, que também funcionam em modo mock."""
    with psycopg.connect(
        os.getenv("DATABASE_URL", ""), connect_timeout=TIMEOUT_CONEXAO_SEGUNDOS
    ) as conexao:
        yield conexao
