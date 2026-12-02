import pytest
from fastapi.testclient import TestClient

from app import main
from app.database import obter_conexao
from app.migracoes import aplicar_migracoes


@pytest.fixture
def cliente(conexao, monkeypatch):
    monkeypatch.delenv("MOCK", raising=False)
    aplicar_migracoes(conexao)
    main.app.dependency_overrides[obter_conexao] = lambda: conexao
    yield TestClient(main.app)
    main.app.dependency_overrides.clear()


def test_fluxo_completo_da_despensa(cliente):
    criado = cliente.post(
        "/despensa/itens", json={"nome": "arroz", "quantidade": 1, "unidade": "KG"}
    )
    assert criado.status_code == 201
    item_id = criado.json()["id"]

    assert [i["nome"] for i in cliente.get("/despensa").json()] == ["arroz"]

    editado = cliente.patch(f"/despensa/itens/{item_id}", json={"quantidade": 2.5})
    assert editado.json()["quantidade"] == 2.5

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


def test_vencimentos_filtra_pela_janela(cliente):
    cliente.post(
        "/despensa/itens",
        json={
            "nome": "leite",
            "quantidade": 1,
            "unidade": "L",
            "validade": "2000-01-01",
        },
    )
    cliente.post(
        "/despensa/itens",
        json={
            "nome": "sal",
            "quantidade": 1,
            "unidade": "KG",
            "validade": "2999-01-01",
        },
    )

    nomes = [i["nome"] for i in cliente.get("/despensa/vencimentos?dias=3").json()]

    assert nomes == ["leite"]


def test_nome_so_com_espacos_responde_422_e_o_nome_e_aparado(cliente):
    em_branco = cliente.post(
        "/despensa/itens", json={"nome": "   ", "quantidade": 1, "unidade": "KG"}
    )
    aparado = cliente.post(
        "/despensa/itens", json={"nome": "  arroz ", "quantidade": 1, "unidade": "KG"}
    )

    assert em_branco.status_code == 422
    assert aparado.json()["nome"] == "arroz"
