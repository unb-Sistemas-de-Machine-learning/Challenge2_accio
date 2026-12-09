import os
from uuid import UUID

import psycopg
import pytest

ESQUEMA_DE_TESTE = "teste_api"
CHAVE_JWT_TESTE = "segredo-de-teste-com-tamanho-suficiente-123456"
USUARIO_LEGADO = UUID("00000000-0000-0000-0000-000000000001")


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


@pytest.fixture
def token_usuario_legado(monkeypatch):
    from app.seguranca import criar_token_de_acesso

    monkeypatch.setenv("JWT_SECRET_KEY", CHAVE_JWT_TESTE)
    return {"Authorization": f"Bearer {criar_token_de_acesso(USUARIO_LEGADO)}"}
