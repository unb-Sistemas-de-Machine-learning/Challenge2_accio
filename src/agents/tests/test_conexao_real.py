import pytest
from conftest import CONFIG_DO_USUARIO, id_da_receita
from falsos import codificar_falso

from agentes.ferramentas.inventario import criar_ferramentas_de_inventario
from agentes.ferramentas.receitas import criar_ferramentas_de_receitas


def test_o_item_adicionado_fica_confirmado_para_outra_conexao(
    abrir_conexao_real, conexao
):
    ferramentas = {
        t.name: t.with_config(CONFIG_DO_USUARIO)
        for t in criar_ferramentas_de_inventario(abrir_conexao_real)
    }

    ferramentas["adicionar_item"].invoke(
        {"nome": "arroz", "quantidade": 2, "unidade": "KG"}
    )

    nomes = [linha[0] for linha in conexao.execute("SELECT nome FROM itens_despensa")]
    assert nomes == ["arroz"]


def test_erro_do_servico_nao_deixa_alteracao_pela_metade(abrir_conexao_real, conexao):
    ferramentas = {
        t.name: t.with_config(CONFIG_DO_USUARIO)
        for t in criar_ferramentas_de_inventario(abrir_conexao_real)
    }

    resultado = ferramentas["remover_item"].invoke({"item_id": 999})

    assert "erro" in resultado
    assert conexao.execute("SELECT count(*) FROM itens_despensa").fetchone()[0] == 0


@pytest.mark.parametrize(
    "ferramenta", ["buscar_receitas", "ver_receita", "cruzar_com_despensa"]
)
def test_as_tools_de_receitas_funcionam_com_a_conexao_de_producao(
    ferramenta, abrir_conexao_real, receitas
):
    tools = {
        t.name: t
        for t in criar_ferramentas_de_receitas(abrir_conexao_real, codificar_falso)
    }
    alvo = id_da_receita(receitas, "chicken fried rice")
    argumentos = {
        "buscar_receitas": {"consulta": "chicken rice"},
        "ver_receita": {"receita_id": alvo},
        "cruzar_com_despensa": {"receita_id": alvo, "itens_da_despensa": ["rice"]},
    }[ferramenta]

    resultado = tools[ferramenta].invoke(argumentos)

    assert resultado
    assert "erro" not in str(resultado)
