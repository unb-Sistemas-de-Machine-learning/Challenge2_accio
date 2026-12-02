from datetime import date, timedelta

import pytest

from app.erros import ErroDeApi
from app.migracoes import aplicar_migracoes
from app.modelos import AtualizacaoDeItemDespensa, NovoItemDespensa, Unidade
from app.servicos import despensa


@pytest.fixture
def banco(conexao):
    aplicar_migracoes(conexao)
    return conexao


def _novo(nome="arroz", quantidade=1, unidade=Unidade.KG, validade=None):
    return NovoItemDespensa(
        nome=nome, quantidade=quantidade, unidade=unidade, validade=validade
    )


def test_adicionar_grava_o_item_como_manual(banco):
    item = despensa.adicionar(banco, _novo(" arroz "))

    assert item.nome == "arroz"
    assert item.origem == "manual"
    assert item.unidade == "KG"
    assert despensa.listar(banco) == [item]


def test_listar_ordena_por_nome(banco):
    despensa.adicionar(banco, _novo("feijão"))
    despensa.adicionar(banco, _novo("arroz"))

    assert [i.nome for i in despensa.listar(banco)] == ["arroz", "feijão"]


def test_atualizar_muda_so_o_que_foi_enviado(banco):
    item = despensa.adicionar(banco, _novo("leite", 2, Unidade.UN))

    atualizado = despensa.atualizar(
        banco, item.id, AtualizacaoDeItemDespensa(quantidade=1.5)
    )

    assert atualizado.quantidade == 1.5
    assert atualizado.nome == "leite"
    assert atualizado.atualizado_em >= item.atualizado_em


def test_atualizar_pode_limpar_a_validade(banco):
    item = despensa.adicionar(banco, _novo(validade=date(2027, 1, 1)))

    atualizado = despensa.atualizar(
        banco, item.id, AtualizacaoDeItemDespensa(validade=None)
    )

    assert atualizado.validade is None


def test_atualizar_recusa_nome_nulo(banco):
    item = despensa.adicionar(banco, _novo())

    with pytest.raises(ErroDeApi) as erro:
        despensa.atualizar(banco, item.id, AtualizacaoDeItemDespensa(nome=None))

    assert erro.value.status_http == 422


def test_atualizar_item_inexistente_devolve_404(banco):
    with pytest.raises(ErroDeApi) as erro:
        despensa.atualizar(banco, 999, AtualizacaoDeItemDespensa(quantidade=1))

    assert erro.value.status_http == 404


def test_remover_apaga_e_repetir_devolve_404(banco):
    item = despensa.adicionar(banco, _novo())

    despensa.remover(banco, item.id)

    assert despensa.listar(banco) == []
    with pytest.raises(ErroDeApi) as erro:
        despensa.remover(banco, item.id)
    assert erro.value.status_http == 404


def test_vencimentos_traz_vencidos_e_a_vencer_dentro_da_janela(banco):
    hoje = date.today()
    despensa.adicionar(banco, _novo("vencido", validade=hoje - timedelta(days=1)))
    despensa.adicionar(banco, _novo("hoje", validade=hoje))
    despensa.adicionar(banco, _novo("em três dias", validade=hoje + timedelta(days=3)))
    despensa.adicionar(banco, _novo("longe", validade=hoje + timedelta(days=10)))
    despensa.adicionar(banco, _novo("sem validade"))

    nomes = [i.nome for i in despensa.listar_vencimentos(banco, dias=3)]

    assert nomes == ["vencido", "hoje", "em três dias"]
