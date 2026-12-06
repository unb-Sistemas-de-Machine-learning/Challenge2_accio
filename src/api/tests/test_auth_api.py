import jwt
import pytest
from fastapi.testclient import TestClient

from app import main
from app.database import obter_conexao, obter_conexao_de_conta
from app.migracoes import aplicar_migracoes
from app.seguranca import EMISSOR_JWT

CHAVE_JWT = "segredo-de-teste-com-tamanho-suficiente-123456"


@pytest.fixture
def cliente(conexao, monkeypatch):
    monkeypatch.delenv("MOCK", raising=False)
    monkeypatch.setenv("JWT_SECRET_KEY", CHAVE_JWT)
    aplicar_migracoes(conexao)
    main.app.dependency_overrides[obter_conexao] = lambda: conexao
    main.app.dependency_overrides[obter_conexao_de_conta] = lambda: conexao
    yield TestClient(main.app)
    main.app.dependency_overrides.clear()


def _cadastrar(cliente, email):
    resposta = cliente.post(
        "/auth/cadastro", json={"email": email, "senha": "senha-segura-123"}
    )
    assert resposta.status_code == 201
    return resposta.json()


def _cabecalho(sessao):
    return {"Authorization": f"Bearer {sessao['access_token']}"}


def test_cadastro_login_e_consulta_da_conta(cliente):
    cadastro = _cadastrar(cliente, "Pessoa@Example.com")

    login = cliente.post(
        "/auth/login",
        json={"email": "pessoa@example.com", "senha": "senha-segura-123"},
    )

    assert login.status_code == 200
    assert cadastro["usuario"]["email"] == "pessoa@example.com"
    assert login.json()["expires_in"] == 3600
    assert (
        cliente.get("/auth/me", headers=_cabecalho(login.json())).json()
        == cadastro["usuario"]
    )


def test_email_duplicado_e_senha_incorreta_sao_recusados(cliente):
    _cadastrar(cliente, "pessoa@example.com")

    duplicada = cliente.post(
        "/auth/cadastro",
        json={"email": "PESSOA@example.com", "senha": "senha-segura-123"},
    )
    senha_incorreta = cliente.post(
        "/auth/login", json={"email": "pessoa@example.com", "senha": "senha-errada"}
    )

    assert duplicada.status_code == 409
    assert duplicada.json()["codigo"] == "conta_existente"
    assert senha_incorreta.status_code == 401
    assert senha_incorreta.json()["codigo"] == "credenciais_invalidas"


def test_rotas_protegidas_recusam_token_ausente_ou_expirado(cliente):
    token_expirado = jwt.encode(
        {"sub": "00000000-0000-0000-0000-000000000001", "iss": EMISSOR_JWT, "exp": 1},
        CHAVE_JWT,
        algorithm="HS256",
    )

    sem_token = cliente.get("/despensa")
    expirado = cliente.get(
        "/despensa", headers={"Authorization": f"Bearer {token_expirado}"}
    )

    assert sem_token.status_code == 401
    assert expirado.status_code == 401
    assert expirado.json()["codigo"] == "token_invalido"


def test_dados_e_perfil_sao_isolados_por_conta(cliente):
    primeira = _cadastrar(cliente, "primeira@example.com")
    segunda = _cadastrar(cliente, "segunda@example.com")
    cabecalho_primeira = _cabecalho(primeira)
    cabecalho_segunda = _cabecalho(segunda)

    criado = cliente.post(
        "/despensa/itens",
        headers=cabecalho_primeira,
        json={"nome": "arroz", "quantidade": 2, "unidade": "KG"},
    )
    perfil_atualizado = cliente.put(
        "/perfil",
        headers=cabecalho_primeira,
        json={
            "perfil": "nutricao",
            "aversoes_alergias": ["amendoim"],
            "preferencias": ["vegetariano"],
        },
    )

    itens_da_segunda = cliente.get("/despensa", headers=cabecalho_segunda)
    perfil_da_segunda = cliente.get("/perfil", headers=cabecalho_segunda)
    item_de_outra_conta = cliente.delete(
        f"/despensa/itens/{criado.json()['id']}", headers=cabecalho_segunda
    )

    assert criado.status_code == 201
    assert perfil_atualizado.status_code == 200
    assert itens_da_segunda.json() == []
    assert perfil_da_segunda.json() == {
        "perfil": "pratico",
        "aversoes_alergias": [],
        "preferencias": [],
    }
    assert item_de_outra_conta.status_code == 404
    assert cliente.get("/despensa", headers=cabecalho_primeira).json()[0]["nome"] == (
        "arroz"
    )
