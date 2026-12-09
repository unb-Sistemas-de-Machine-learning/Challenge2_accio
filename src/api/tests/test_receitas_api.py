from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app import main
from app.database import obter_conexao, obter_conexao_de_conta
from app.migracoes import aplicar_migracoes
from app.modelos import IngredienteReceita, ReceitaCitada
from app.seguranca import criar_token_de_acesso


@pytest.fixture
def cliente(conexao, monkeypatch, token_usuario_legado):
    monkeypatch.delenv("MOCK", raising=False)
    aplicar_migracoes(conexao)
    main.app.dependency_overrides[obter_conexao] = lambda: conexao
    main.app.dependency_overrides[obter_conexao_de_conta] = lambda: conexao
    yield TestClient(main.app, headers=token_usuario_legado)
    main.app.dependency_overrides.clear()


def _receita(*ingredientes: tuple[str, str]) -> dict:
    receita = {
        "id": 1504,
        "titulo": "Arroz frito",
        "descricao": "Arroz com ovos.",
        "link": None,
        "ingredientes_que_tenho": [
            IngredienteReceita(nome=nome, quantidade=quantidade).model_dump()
            for nome, quantidade in ingredientes
        ],
        "ingredientes_que_faltam": [],
        "porcoes": 2,
        "tempo_preparo_min": 20,
        "modo_preparo": ["Misture e sirva."],
        "valores_nutricionais": {
            "calorias_kcal": None,
            "proteinas_g": None,
            "carboidratos_g": None,
            "gorduras_totais_g": None,
            "gorduras_saturadas_g": None,
            "fibras_g": None,
            "acucares_g": None,
            "sodio_mg": None,
            "estimada": True,
        },
    }
    return ReceitaCitada.model_validate(receita).model_dump(mode="json")


def _registrar(cliente: TestClient, receita: dict) -> int:
    resposta = cliente.post("/receitas/usos", json={"receita": receita})
    assert resposta.status_code == 201
    return resposta.json()["id"]


def test_ultimos_sete_usos_sao_ordenados_e_separados_por_usuario(cliente, conexao):
    receita = _receita(("ovos", "2 unidades"))
    ids = [_registrar(cliente, receita) for _ in range(8)]

    resposta = cliente.get("/receitas/usos")

    assert resposta.status_code == 200
    assert [uso["id"] for uso in resposta.json()] == list(reversed(ids[-7:]))
    outro_usuario = uuid4()
    conexao.execute(
        """
        INSERT INTO usuarios (id, email, senha_hash, ativo)
        VALUES (%s, %s, NULL, FALSE)
        """,
        (outro_usuario, f"{outro_usuario}@invalid.local"),
    )
    outro_token = criar_token_de_acesso(outro_usuario)
    cliente_outro = TestClient(
        main.app, headers={"Authorization": f"Bearer {outro_token}"}
    )

    assert cliente_outro.get("/receitas/usos").json() == []


def test_desconto_de_ingrediente_compativel_e_idempotente(cliente):
    criado = cliente.post(
        "/despensa/itens",
        json={"nome": "ovos", "quantidade": 3, "unidade": "UN"},
    )
    assert criado.status_code == 201
    uso_id = _registrar(cliente, _receita(("ovos", "2 unidades")))

    previa = cliente.post(f"/receitas/usos/{uso_id}/previsualizar-desconto")
    assert previa.status_code == 200
    assert previa.json()["descontados"][0]["quantidade_restante"] == 1

    primeira = cliente.post(f"/receitas/usos/{uso_id}/descontar")
    segunda = cliente.post(f"/receitas/usos/{uso_id}/descontar")

    assert primeira.json() == segunda.json()
    assert cliente.get("/despensa").json()[0]["quantidade"] == 1
    assert cliente.get("/receitas/usos").json()[0]["desconto"] == primeira.json()


def test_desconto_converte_gramas_para_quilogramas(cliente):
    cliente.post(
        "/despensa/itens",
        json={"nome": "arroz", "quantidade": 1, "unidade": "KG"},
    )
    uso_id = _registrar(cliente, _receita(("arroz", "500 g")))

    resposta = cliente.post(f"/receitas/usos/{uso_id}/descontar")

    assert resposta.status_code == 200
    assert resposta.json()["descontados"][0]["quantidade_restante"] == 0.5
    assert cliente.get("/despensa").json()[0]["quantidade"] == 0.5


def test_unidade_nao_compativel_e_estoque_insuficiente_sao_ignorados(cliente):
    cliente.post(
        "/despensa/itens",
        json={"nome": "arroz", "quantidade": 1, "unidade": "KG"},
    )
    cliente.post(
        "/despensa/itens",
        json={"nome": "ovos", "quantidade": 1, "unidade": "UN"},
    )
    uso_id = _registrar(
        cliente, _receita(("arroz", "2 xícaras"), ("ovos", "2 unidades"))
    )

    resposta = cliente.post(f"/receitas/usos/{uso_id}/descontar")

    assert resposta.status_code == 200
    assert resposta.json()["descontados"] == []
    assert {item["motivo"] for item in resposta.json()["ignorados"]} == {
        "quantidade_ou_unidade_nao_compativel",
        "quantidade_insuficiente_na_despensa",
    }
    assert sorted(item["quantidade"] for item in cliente.get("/despensa").json()) == [
        1,
        1,
    ]


def test_uso_de_outro_usuario_nao_pode_descontar_ingredientes(cliente, conexao):
    outro_usuario = UUID("00000000-0000-0000-0000-000000000002")
    conexao.execute(
        """
        INSERT INTO usuarios (id, email, senha_hash, ativo)
        VALUES (%s, 'outro@invalid.local', NULL, FALSE)
        """,
        (outro_usuario,),
    )
    outro_token = criar_token_de_acesso(outro_usuario)
    outro_cliente = TestClient(
        main.app, headers={"Authorization": f"Bearer {outro_token}"}
    )
    uso_id = _registrar(outro_cliente, _receita(("ovos", "1 unidade")))

    resposta = cliente.post(f"/receitas/usos/{uso_id}/descontar")

    assert resposta.status_code == 404
    assert resposta.json()["codigo"] == "receita_nao_encontrada"
