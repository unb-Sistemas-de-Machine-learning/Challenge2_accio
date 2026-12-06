import pytest
from fastapi.testclient import TestClient

from app import main
from app.database import obter_conexao, obter_conexao_de_conta
from app.migracoes import aplicar_migracoes


@pytest.fixture
def cliente(conexao, monkeypatch, token_usuario_legado):
    monkeypatch.delenv("MOCK", raising=False)
    aplicar_migracoes(conexao)
    main.app.dependency_overrides[obter_conexao] = lambda: conexao
    main.app.dependency_overrides[obter_conexao_de_conta] = lambda: conexao
    yield TestClient(main.app, headers=token_usuario_legado)
    main.app.dependency_overrides.clear()


def test_fluxo_completo_da_despensa(cliente):
    criado = cliente.post(
        "/despensa/itens",
        json={
            "nome": "arroz",
            "nome_tbca": "Arroz, tipo 1, cru",
            "quantidade": 1,
            "unidade": "KG",
        },
    )
    assert criado.status_code == 201
    item_id = criado.json()["id"]
    assert criado.json()["nome_tbca"] == "Arroz, tipo 1, cru"

    itens = cliente.get("/despensa").json()
    assert [i["nome"] for i in itens] == ["arroz"]
    assert itens[0]["nome_tbca"] == "Arroz, tipo 1, cru"

    editado = cliente.patch(
        f"/despensa/itens/{item_id}",
        json={"quantidade": 2.5, "nome_tbca": "Arroz, tipo 1, cozido"},
    )
    assert editado.json()["quantidade"] == 2.5
    assert editado.json()["nome_tbca"] == "Arroz, tipo 1, cozido"

    tbca_removida = cliente.patch(
        f"/despensa/itens/{item_id}", json={"nome_tbca": None}
    )
    assert tbca_removida.json()["nome_tbca"] is None

    assert cliente.delete(f"/despensa/itens/{item_id}").status_code == 204
    assert cliente.get("/despensa").json() == []


def test_item_inexistente_responde_404_no_formato_de_erro(cliente):
    resposta = cliente.delete("/despensa/itens/999")

    assert resposta.status_code == 404
    assert resposta.json()["codigo"] == "item_nao_encontrado"


def test_quantidade_invalida_responde_422(cliente):
    resposta = cliente.post(
        "/despensa/itens", json={"nome": "arroz", "quantidade": 0, "unidade": "KG"}
    )

    assert resposta.status_code == 422
