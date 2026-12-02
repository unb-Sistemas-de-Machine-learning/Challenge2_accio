import os
from collections.abc import Callable
from contextlib import AbstractContextManager

import psycopg

AbrirConexao = Callable[[], AbstractContextManager[psycopg.Connection]]


def abrir_conexao() -> AbstractContextManager[psycopg.Connection]:
    """Uma conexão por chamada de tool: confirma ao sair e desfaz se der erro."""
    return psycopg.connect(os.environ["DATABASE_URL"])
