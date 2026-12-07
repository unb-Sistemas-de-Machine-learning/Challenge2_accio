import pytest
from fastapi.testclient import TestClient

from app import main
from app.mock import exemplo
from app.modelos import ReceitaCitada
from app.servicos.chat import obter_servico_de_chat
from tests.conftest import USUARIO_LEGADO


class ChatFalso:
    def __init__(self, receitas=()):
        self.receitas = list(receitas)
        self.pedidos = []

    def responder(self, mensagem, conversa_id, usuario_id, perfil):
        self.pedidos.append((mensagem, conversa_id, usuario_id, perfil))
        return {"resposta": "Sugiro o arroz frito.", "receitas_citadas": self.receitas}


@pytest.fixture
def chat(monkeypatch, token_usuario_legado):
    monkeypatch.delenv("MOCK", raising=False)
    receita = exemplo(ReceitaCitada).model_dump()
    falso = ChatFalso([receita, {**receita, "id": 2, "porcoes": 0}])
    main.app.dependency_overrides[obter_servico_de_chat] = lambda: falso
    yield TestClient(main.app, headers=token_usuario_legado), falso
    main.app.dependency_overrides.clear()


def test_chat_real_responde_com_o_usuario_do_token_e_o_perfil(chat):
    cliente, falso = chat

    resposta = cliente.post(
        "/chat", json={"mensagem": "um jantar leve", "perfil": "nutricao"}
    )

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["conversa_id"].startswith("c-")
    assert corpo["resposta"] == "Sugiro o arroz frito."
    mensagem, conversa_id, usuario_id, perfil = falso.pedidos[0]
    assert (mensagem, conversa_id, usuario_id, perfil) == (
        "um jantar leve",
        corpo["conversa_id"],
        USUARIO_LEGADO,
        "nutricao",
    )


def test_receita_fora_do_contrato_fica_de_fora_sem_derrubar_a_resposta(chat):
    cliente, _ = chat

    corpo = cliente.post("/chat", json={"mensagem": "oi", "perfil": "pratico"}).json()

    assert [r["id"] for r in corpo["receitas_citadas"]] == [1504]


def test_a_conversa_continua_com_o_id_enviado(chat):
    cliente, falso = chat

    corpo = cliente.post(
        "/chat",
        json={"mensagem": "e outra?", "perfil": "pratico", "conversa_id": "c-1"},
    ).json()

    assert corpo["conversa_id"] == "c-1"
    assert falso.pedidos[0][1] == "c-1"


def test_chat_exige_login(chat):
    cliente, falso = chat
    cliente.headers.pop("Authorization")

    assert (
        cliente.post("/chat", json={"mensagem": "oi", "perfil": "pratico"}).status_code
        == 401
    )
    assert falso.pedidos == []
