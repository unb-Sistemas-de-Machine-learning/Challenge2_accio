import pytest

from receitas.fusao import fundir_rrf


def ids(fundidos):
    return [f.id for f in fundidos]


def test_pontuacao_soma_o_inverso_das_posicoes():
    [primeiro, *_] = fundir_rrf({"a": [7, 8], "b": [9, 7]})

    assert primeiro.id == 7
    assert primeiro.pontuacao == pytest.approx(1 / 61 + 1 / 62)
    assert primeiro.posicoes == {"a": 1, "b": 2}


def test_item_em_duas_listas_supera_o_primeiro_de_uma_so():
    fundidos = fundir_rrf({"a": [1, 3], "b": [2, 3]})

    assert ids(fundidos)[0] == 3


def test_item_de_uma_lista_so_continua_no_resultado():
    assert ids(fundir_rrf({"a": [1], "b": [2], "c": []})) == [1, 2]


def test_empate_e_resolvido_pelo_id():
    assert ids(fundir_rrf({"a": [5], "b": [4]})) == [4, 5]


def test_repeticao_na_mesma_lista_conta_uma_vez():
    [fundido] = fundir_rrf({"a": [1, 1]})

    assert fundido.pontuacao == pytest.approx(1 / 61)


def test_k_controla_o_peso_das_primeiras_posicoes():
    listas = {"a": [1, 2, 3], "b": [4, 5, 3]}

    assert ids(fundir_rrf(listas, k=60))[0] == 3
    assert ids(fundir_rrf(listas, k=0))[0] == 1


def test_sem_resultados():
    assert fundir_rrf({"a": [], "b": []}) == []
