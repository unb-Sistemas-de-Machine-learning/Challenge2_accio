import pytest

from receitas.rerank import LIMITE_REORDENADO, ranquear, texto_para_rerank


def test_texto_para_rerank_combina_titulo_e_ingredientes():
    assert texto_para_rerank("chicken fried rice", "chicken, rice") == (
        "chicken fried rice. chicken, rice"
    )


def test_ranquear_ordena_por_pontuacao_e_corta_no_limite():
    itens = [(i, f"receita {i}") for i in range(1, 8)]
    notas = {f"receita {i}": float(i) for i in range(1, 8)}

    resultado = ranquear("chicken", itens, lambda _, textos: [notas[t] for t in textos])

    assert len(resultado) == LIMITE_REORDENADO == 5
    assert resultado == [(7, 7.0), (6, 6.0), (5, 5.0), (4, 4.0), (3, 3.0)]


def test_ranquear_desempata_pelo_id():
    itens = [(9, "b"), (3, "a"), (5, "c")]

    resultado = ranquear("soup", itens, lambda _, textos: [1.0 for _ in textos])

    assert [id_ for id_, _ in resultado] == [3, 5, 9]


def test_ranquear_sem_limite_devolve_todos():
    itens = [(i, f"r{i}") for i in range(1, 8)]

    resultado = ranquear(
        "soup",
        itens,
        lambda _, textos: [float(i) for i in range(len(textos))],
        limite=None,
    )

    assert len(resultado) == 7


def test_ranquear_lista_vazia_nao_chama_modelo():
    chamadas = []

    def pontuar(consulta, textos):
        chamadas.append((consulta, textos))
        return []

    assert ranquear("soup", [], pontuar) == []
    assert chamadas == []


def test_ranquear_limite_zero_devolve_vazio():
    assert ranquear("soup", [(1, "tomato soup")], lambda _, __: [1.0], limite=0) == []


def test_ranquear_recusa_limite_negativo():
    with pytest.raises(ValueError, match="negativo"):
        ranquear("soup", [(1, "tomato soup")], lambda _, __: [1.0], limite=-1)


def test_ranquear_recusa_quantidade_de_notas_incompativel():
    with pytest.raises(ValueError, match="esperadas 2"):
        ranquear("soup", [(1, "a"), (2, "b")], lambda _, __: [0.5])
