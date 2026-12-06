import os
from contextlib import nullcontext

import psycopg
import pytest
from app.migracoes import aplicar_migracoes
from falsos import RECEITAS_DE_TESTE, codificar_falso
from receitas.carga import carregar
from receitas.embeddings import gerar_embeddings
from receitas.esquema import aplicar_esquema

ESQUEMA_DE_TESTE = "teste_agentes"


@pytest.fixture
def conexao():
    url = os.getenv("TEST_DATABASE_URL")
    if not url and os.getenv("CI"):
        pytest.fail(
            "na CI, TEST_DATABASE_URL é obrigatória: os testes com banco não podem ser pulados"
        )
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


@pytest.fixture
def receitas(conexao):
    aplicar_esquema(conexao)
    linhas = [
        {
            "uid": titulo,
            "name": titulo,
            "description": "",
            "link": f"https://exemplo.test/{titulo.replace(' ', '-')}",
            "ner": ner,
            "ingredients": ner,
            "steps": "cook it .",
        }
        for titulo, ner in RECEITAS_DE_TESTE.items()
    ]
    carregar(conexao, linhas)
    gerar_embeddings(conexao, codificar_falso)
    return conexao


def id_da_receita(conexao, titulo):
    return conexao.execute(
        "SELECT id FROM receitas WHERE titulo = %s", (titulo,)
    ).fetchone()[0]


@pytest.fixture
def abrir_conexao_real(conexao):
    """Conexão como em produção: uma por chamada, sem autocommit, confirmada ao sair."""
    url = os.environ["TEST_DATABASE_URL"]
    opcoes = f"-c search_path={ESQUEMA_DE_TESTE},public"
    return lambda: psycopg.connect(url, options=opcoes)
