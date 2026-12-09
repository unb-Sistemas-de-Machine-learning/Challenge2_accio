from uuid import UUID

import pytest

from app.erros import ErroDeApi
from app.migracoes import aplicar_migracoes
from app.modelos import AtualizacaoDeItemDespensa, NovoItemDespensa, Unidade
from app.servicos import despensa

USUARIO_TESTE = UUID("00000000-0000-0000-0000-000000000001")


@pytest.fixture
def banco(conexao):
    aplicar_migracoes(conexao)
    return conexao


def _novo(nome="arroz", quantidade=1, unidade=Unidade.KG):
    return NovoItemDespensa(nome=nome, quantidade=quantidade, unidade=unidade)


def test_adicionar_grava_o_item_como_manual(banco):
    item = despensa.adicionar(banco, _novo(" arroz "), USUARIO_TESTE)

    assert item.nome == "arroz"
    assert item.origem == "manual"
    assert item.unidade == "KG"
    assert despensa.listar(banco, USUARIO_TESTE) == [item]


def test_listar_ordena_por_nome(banco):
    despensa.adicionar(banco, _novo("feijão"), USUARIO_TESTE)
    despensa.adicionar(banco, _novo("arroz"), USUARIO_TESTE)

    assert [i.nome for i in despensa.listar(banco, USUARIO_TESTE)] == [
        "arroz",
        "feijão",
    ]


def test_atualizar_muda_so_o_que_foi_enviado(banco):
    item = despensa.adicionar(banco, _novo("leite", 2, Unidade.UN), USUARIO_TESTE)

    atualizado = despensa.atualizar(
        banco, item.id, USUARIO_TESTE, AtualizacaoDeItemDespensa(quantidade=1.5)
    )

    assert atualizado.quantidade == 1.5
    assert atualizado.nome == "leite"
    assert atualizado.atualizado_em >= item.atualizado_em


def test_atualizar_recusa_nome_nulo(banco):
    item = despensa.adicionar(banco, _novo(), USUARIO_TESTE)

    with pytest.raises(ErroDeApi) as erro:
        despensa.atualizar(
            banco, item.id, USUARIO_TESTE, AtualizacaoDeItemDespensa(nome=None)
        )

    assert erro.value.status_http == 422


def test_atualizar_item_inexistente_devolve_404(banco):
    with pytest.raises(ErroDeApi) as erro:
        despensa.atualizar(
            banco, 999, USUARIO_TESTE, AtualizacaoDeItemDespensa(quantidade=1)
        )

    assert erro.value.status_http == 404


def test_remover_apaga_e_repetir_devolve_404(banco):
    item = despensa.adicionar(banco, _novo(), USUARIO_TESTE)

    despensa.remover(banco, item.id, USUARIO_TESTE)

    assert despensa.listar(banco, USUARIO_TESTE) == []
    with pytest.raises(ErroDeApi) as erro:
        despensa.remover(banco, item.id, USUARIO_TESTE)
    assert erro.value.status_http == 404
