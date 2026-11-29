from fastapi.testclient import TestClient

from app import main
from app.database import banco_disponivel

client = TestClient(main.app)


def test_health_responde_ok_quando_banco_disponivel(monkeypatch):
    monkeypatch.setattr(main, "banco_disponivel", lambda: True)

    resposta = client.get("/health")

    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok", "banco": "ok"}


def test_health_responde_503_quando_banco_indisponivel(monkeypatch):
    monkeypatch.setattr(main, "banco_disponivel", lambda: False)

    resposta = client.get("/health")

    assert resposta.status_code == 503
    assert resposta.json() == {"status": "erro", "banco": "indisponivel"}


def test_banco_disponivel_retorna_falso_com_banco_inalcancavel(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://usuario:senha@127.0.0.1:1/banco")

    assert banco_disponivel() is False
