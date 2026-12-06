import json
from pathlib import Path

import pytest

ARQUIVO = Path(__file__).resolve().parents[1] / "avaliacao" / "conversas.json"
ROTAS = {"inventario", "receitas", "responder"}
TOOLS = {
    "consultar_despensa",
    "adicionar_item",
    "atualizar_item",
    "remover_item",
    "listar_vencimentos",
    "ler_nota",
    "verificar_nota_repetida",
    "propor_itens",
    "buscar_receitas",
    "cruzar_com_despensa",
}


@pytest.fixture(scope="module")
def arquivo() -> dict:
    return json.loads(ARQUIVO.read_text(encoding="utf-8"))


def test_tem_cerca_de_30_conversas_com_ids_unicos(arquivo):
    ids = [c["id"] for c in arquivo["conversas"]]

    assert 28 <= len(ids) <= 35
    assert len(ids) == len(set(ids))


def test_toda_conversa_tem_rotas_e_tools_conhecidas(arquivo):
    for c in arquivo["conversas"]:
        assert c["mensagem"].strip(), c["id"]
        assert c["rotas_esperadas"], c["id"]
        assert set(c["rotas_esperadas"]) <= ROTAS, c["id"]
        assert set(c["tools_esperadas"]) <= TOOLS, c["id"]
        assert c["perfil"] in {"pratico", "nutricao"}, c["id"]


def test_responder_sozinho_nao_chama_nenhuma_tool(arquivo):
    for c in arquivo["conversas"]:
        if c["rotas_esperadas"] == ["responder"]:
            assert c["tools_esperadas"] == [], c["id"]


def test_mensagem_com_nota_traz_imagem_e_vai_para_o_inventario(arquivo):
    notas = [c for c in arquivo["conversas"] if c["categoria"] == "nota"]

    assert len(notas) >= 4
    assert all(c["imagem"] and c["rotas_esperadas"][0] == "inventario" for c in notas)


def test_as_rotas_cobrem_os_tres_destinos_e_a_sequencia_inventario_receitas(arquivo):
    sequencias = {tuple(c["rotas_esperadas"]) for c in arquivo["conversas"]}

    assert {("inventario",), ("receitas",), ("responder",)} <= sequencias
    assert ("inventario", "receitas") in sequencias


def test_despensa_base_tem_itens_validos(arquivo):
    unidades = {"UN", "KG", "G", "L", "ML", "PCT", "CX"}
    for item in arquivo["despensa_base"]:
        assert item["nome"].strip()
        assert item["quantidade"] > 0
        assert item["unidade"] in unidades
