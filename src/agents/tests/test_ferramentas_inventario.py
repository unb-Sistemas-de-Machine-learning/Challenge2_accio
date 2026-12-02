from datetime import date, timedelta

import pytest

from agentes.ferramentas.inventario import criar_ferramentas_de_inventario


@pytest.fixture
def ferramentas(abrir_conexao):
    return {t.name: t for t in criar_ferramentas_de_inventario(abrir_conexao)}


def test_cada_ferramenta_tem_descricao_para_o_modelo(ferramentas):
    assert set(ferramentas) == {
        "consultar_despensa",
        "listar_vencimentos",
        "adicionar_item",
        "atualizar_item",
        "remover_item",
    }
    assert all(len(t.description) > 40 for t in ferramentas.values())


def test_a_unidade_aceita_so_as_do_sistema(ferramentas):
    esquema = ferramentas["adicionar_item"].args_schema.model_json_schema()

    assert set(esquema["$defs"]["Unidade"]["enum"]) == {
        "UN",
        "KG",
        "G",
        "L",
        "ML",
        "PCT",
        "CX",
    }


def test_adicionar_e_consultar(ferramentas, conexao):
    adicionado = ferramentas["adicionar_item"].invoke(
        {"nome": "arroz", "quantidade": 2, "unidade": "KG"}
    )

    assert adicionado["nome"] == "arroz" and adicionado["quantidade"] == 2
    assert ferramentas["consultar_despensa"].invoke({}) == [adicionado]
    origem = conexao.execute("SELECT origem FROM itens_despensa").fetchone()[0]
    assert origem == "chat"


def test_dado_invalido_volta_como_erro_para_o_modelo_corrigir(ferramentas):
    resposta = ferramentas["adicionar_item"].invoke(
        {"nome": "arroz", "quantidade": 0, "unidade": "KG"}
    )

    assert "erro" in resposta
    assert ferramentas["consultar_despensa"].invoke({}) == []


def test_atualizar_muda_a_quantidade_total(ferramentas):
    item = ferramentas["adicionar_item"].invoke(
        {"nome": "ovos", "quantidade": 6, "unidade": "UN"}
    )

    atualizado = ferramentas["atualizar_item"].invoke(
        {"item_id": item["id"], "quantidade": 4}
    )

    assert atualizado["quantidade"] == 4


def test_item_inexistente_volta_como_erro(ferramentas):
    assert "erro" in ferramentas["atualizar_item"].invoke(
        {"item_id": 999, "quantidade": 1}
    )
    assert "erro" in ferramentas["remover_item"].invoke({"item_id": 999})


def test_remover_tira_da_despensa(ferramentas):
    item = ferramentas["adicionar_item"].invoke(
        {"nome": "leite", "quantidade": 1, "unidade": "L"}
    )

    assert ferramentas["remover_item"].invoke({"item_id": item["id"]}) == {
        "removido": item["id"]
    }
    assert ferramentas["consultar_despensa"].invoke({}) == []


def test_vencimentos_trazem_vencidos_e_proximos_mas_nao_os_distantes(ferramentas):
    hoje = date.today()
    for nome, dias in (("iogurte", -2), ("leite", 2), ("arroz", 90)):
        ferramentas["adicionar_item"].invoke(
            {
                "nome": nome,
                "quantidade": 1,
                "unidade": "UN",
                "validade": (hoje + timedelta(days=dias)).isoformat(),
            }
        )

    nomes = [i["nome"] for i in ferramentas["listar_vencimentos"].invoke({"dias": 3})]

    assert nomes == ["iogurte", "leite"]


def test_nome_em_branco_volta_como_erro_para_o_modelo(ferramentas):
    resultado = ferramentas["adicionar_item"].invoke(
        {"nome": "   ", "quantidade": 1, "unidade": "KG"}
    )

    assert "erro" in resultado
