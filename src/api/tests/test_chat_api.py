from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app import main
from app.database import obter_conexao_de_conta
from app.migracoes import aplicar_migracoes
from app.mock import exemplo
from app.modelos import ReceitaCitada
from app.seguranca import criar_token_de_acesso
from app.servicos.chat import obter_servico_de_chat
from tests.conftest import USUARIO_LEGADO


class ChatFalso:
    def __init__(self, receitas=()):
        self.receitas = list(receitas)
        self.pedidos = []
        self.imagens = []

    def responder(self, mensagem, conversa_id, usuario_id, perfil, imagem=None):
        self.pedidos.append((mensagem, conversa_id, usuario_id, perfil))
        self.imagens.append(imagem)
        return {
            "resposta": "Sugiro o arroz frito.",
            "receitas_citadas": self.receitas,
            "rascunho_nota_id": 12 if imagem else None,
        }


@pytest.fixture
def chat(conexao, monkeypatch, token_usuario_legado):
    aplicar_migracoes(conexao)
    monkeypatch.delenv("MOCK", raising=False)
    receita = exemplo(ReceitaCitada).model_dump()
    falso = ChatFalso([receita, {**receita, "id": 2, "porcoes": 0}])
    main.app.dependency_overrides[obter_conexao_de_conta] = lambda: conexao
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


def test_a_foto_chega_decodificada_e_a_resposta_aponta_o_rascunho(chat):
    cliente, falso = chat

    corpo = cliente.post(
        "/chat",
        json={
            "mensagem": "minha nota",
            "perfil": "pratico",
            "imagem_base64": "Zm90bw==",
        },
    ).json()

    assert falso.imagens == [b"foto"]
    assert corpo["rascunho_nota_id"] == 12


def test_historico_persiste_turnos_e_reabre_a_mesma_conversa(chat):
    cliente, _ = chat

    primeira = cliente.post(
        "/chat",
        json={
            "mensagem": "um jantar leve; considere também as restrições alimentares.",
            "texto_exibido": "um jantar leve",
            "perfil": "nutricao",
        },
    ).json()
    segunda = cliente.post(
        "/chat",
        json={
            "mensagem": "mais uma ideia",
            "perfil": "pratico",
            "conversa_id": primeira["conversa_id"],
        },
    ).json()
    historico = cliente.get("/chat/historico")

    assert segunda["conversa_id"] == primeira["conversa_id"]
    assert historico.status_code == 200
    corpo = historico.json()
    assert corpo["conversa_id"] == primeira["conversa_id"]
    assert [mensagem["autor"] for mensagem in corpo["mensagens"]] == [
        "voce",
        "assistente",
        "voce",
        "assistente",
    ]
    assert corpo["mensagens"][0]["texto"] == "um jantar leve"
    assert corpo["mensagens"][1]["mostrar_nutricao"] is True
    assert corpo["mensagens"][1]["receitas_citadas"][0]["id"] == 1504


def test_historico_retem_apenas_as_ultimas_vinte_mensagens(chat, conexao):
    cliente, _ = chat
    conversa_id = None

    for numero in range(1, 13):
        resposta = cliente.post(
            "/chat",
            json={
                "mensagem": f"mensagem {numero}",
                "perfil": "pratico",
                "conversa_id": conversa_id,
            },
        )
        assert resposta.status_code == 200
        conversa_id = resposta.json()["conversa_id"]

    historico = cliente.get("/chat/historico").json()["mensagens"]
    quantidade_persistida = conexao.execute(
        "SELECT count(*) FROM mensagens_chat WHERE conversa_id = %s",
        (conversa_id,),
    ).fetchone()[0]

    assert len(historico) == 20
    assert quantidade_persistida == 20
    assert historico[0]["texto"] == "mensagem 3"
    assert historico[-1]["autor"] == "assistente"


def test_historico_e_conversa_sao_isolados_por_usuario(chat, conexao):
    cliente, _ = chat
    conversa_id = cliente.post(
        "/chat", json={"mensagem": "uma refeição", "perfil": "pratico"}
    ).json()["conversa_id"]
    outro_usuario = UUID("00000000-0000-0000-0000-000000000022")
    conexao.execute(
        """
        INSERT INTO usuarios (id, email, senha_hash, ativo)
        VALUES (%s, 'outro-chat@invalid.local', NULL, FALSE)
        """,
        (outro_usuario,),
    )
    outro_token = criar_token_de_acesso(outro_usuario)
    cliente_outro = TestClient(
        main.app, headers={"Authorization": f"Bearer {outro_token}"}
    )

    historico = cliente_outro.get("/chat/historico")
    acesso = cliente_outro.post(
        "/chat",
        json={
            "mensagem": "continuar",
            "perfil": "pratico",
            "conversa_id": conversa_id,
        },
    )

    assert historico.status_code == 200
    assert historico.json()["mensagens"] == []
    assert historico.json()["conversa_id"] != conversa_id
    assert acesso.status_code == 404
    assert acesso.json()["codigo"] == "conversa_nao_encontrada"


def test_historico_do_mock_salva_a_mensagem_sem_a_imagem(chat, monkeypatch):
    cliente, _ = chat
    monkeypatch.setenv("MOCK", "1")

    resposta = cliente.post(
        "/chat",
        json={
            "mensagem": "segue minha nota",
            "perfil": "pratico",
            "imagem_base64": "Zm90bw==",
        },
    )
    historico = cliente.get("/chat/historico")

    assert resposta.status_code == 200
    assert historico.status_code == 200
    assert historico.json()["mensagens"][0]["texto"] == "Foto da nota"
    assert "Zm90bw==" not in historico.text


def test_consulta_pontual_de_receitas_nao_e_adicionada_ao_historico(chat):
    cliente, _ = chat

    resposta = cliente.post(
        "/chat",
        json={
            "mensagem": "Quero uma receita para 2 porções.",
            "perfil": "pratico",
            "salvar_historico": False,
        },
    )
    historico = cliente.get("/chat/historico")

    assert resposta.status_code == 200
    assert historico.status_code == 200
    assert historico.json()["mensagens"] == []


def test_foto_que_nao_e_base64_e_recusada(chat):
    cliente, falso = chat

    resposta = cliente.post(
        "/chat",
        json={"mensagem": "minha nota", "perfil": "pratico", "imagem_base64": "###"},
    )

    assert resposta.status_code == 422
    assert resposta.json()["codigo"] == "imagem_invalida"
    assert falso.pedidos == []
