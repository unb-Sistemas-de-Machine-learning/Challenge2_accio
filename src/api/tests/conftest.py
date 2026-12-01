import os

import psycopg
import pytest

ESQUEMA_DE_TESTE = "teste_api"


@pytest.fixture
def conexao():
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("defina TEST_DATABASE_URL para os testes com Postgres")
    with psycopg.connect(url, autocommit=True) as conexao:
        conexao.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA_DE_TESTE} CASCADE")
        conexao.execute(f"CREATE SCHEMA {ESQUEMA_DE_TESTE}")
        conexao.execute(f"SET search_path TO {ESQUEMA_DE_TESTE}, public")
        yield conexao
        conexao.execute(f"DROP SCHEMA {ESQUEMA_DE_TESTE} CASCADE")
