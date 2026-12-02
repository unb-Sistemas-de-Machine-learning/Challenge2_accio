import os
from contextlib import nullcontext

import psycopg
import pytest
from app.migracoes import aplicar_migracoes

ESQUEMA_DE_TESTE = "teste_agentes"


@pytest.fixture
def conexao():
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("defina TEST_DATABASE_URL para os testes com Postgres")
    with psycopg.connect(url, autocommit=True) as conexao:
        conexao.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA_DE_TESTE} CASCADE")
        conexao.execute(f"CREATE SCHEMA {ESQUEMA_DE_TESTE}")
        conexao.execute(f"SET search_path TO {ESQUEMA_DE_TESTE}, public")
        aplicar_migracoes(conexao)
        yield conexao
        conexao.execute(f"DROP SCHEMA {ESQUEMA_DE_TESTE} CASCADE")


@pytest.fixture
def abrir_conexao(conexao):
    return lambda: nullcontext(conexao)
