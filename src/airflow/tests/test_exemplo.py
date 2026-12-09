from unittest.mock import Mock

import pytest

from tarefas.exemplo import resumo_das_receitas


def conexao_com_total(total):
    conexao = Mock()
    conexao.execute.return_value.fetchone.return_value = (total,)
    return conexao


def test_devolve_o_total_de_receitas():
    assert resumo_das_receitas(conexao_com_total(3)) == {"receitas": 3}


def test_falha_com_mensagem_clara_se_a_tabela_estiver_vazia():
    with pytest.raises(ValueError, match="rode a carga"):
        resumo_das_receitas(conexao_com_total(0))
