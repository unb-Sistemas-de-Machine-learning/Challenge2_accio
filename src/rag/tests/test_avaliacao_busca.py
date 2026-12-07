import pytest

from receitas import avaliacao_busca as avaliacao


def test_recall_divide_pelo_que_cabe_no_topo():
    assert avaliacao.recall(["a", "x", "b"], {"a", "b"}, 5) == 1.0
    assert avaliacao.recall(["a", "x", "y"], set("abcdefgh"), 5) == 0.2
    assert avaliacao.recall(["x"], set(), 5) == 0.0


@pytest.mark.parametrize(
    ("ordem", "esperado"),
    [(["a", "x"], 1.0), (["x", "y", "a"], 1 / 3), (["x", "y"], 0.0)],
)
def test_mrr_usa_a_primeira_relevante(ordem, esperado):
    assert avaliacao.mrr(ordem, {"a"}, 10) == pytest.approx(esperado)


def test_conta_o_que_o_conjunto_nao_julgou():
    medidas = avaliacao.medir(["a", "b", "novo", "c"], {"a"}, {"a", "b", "c"})

    assert medidas["nao_julgadas@10"] == 0.25


def test_avaliar_compara_as_tres_configuracoes(monkeypatch):
    chamadas = []

    class Candidata:
        def __init__(self, hash_):
            self.receita = {"hash": hash_}

    def buscar_falso(_conexao, texto, _codificar, listas, limite, reordenar):
        chamadas.append((texto, listas, reordenar is not None))
        ordem = ["a", "x"] if reordenar else ["x", "a"]
        return [Candidata(h) for h in ordem]

    class Conexao:
        def execute(self, _sql, _parametros):
            return [("a",)]

    monkeypatch.setattr(avaliacao, "buscar", buscar_falso)
    consultas = [
        {
            "id": "r1",
            "tema": "tipo",
            "en": "soup",
            "pt": None,
            "relevantes": [{"hash": "a"}, {"hash": "saiu-do-banco"}],
            "julgados_nao_relevantes": [{"hash": "x"}],
        }
    ]

    a_julgar = {}

    medidas = avaliacao.avaliar(
        Conexao(), consultas, None, lambda *_: [], a_julgar=a_julgar
    )

    assert a_julgar == {}

    assert [c[1:] for c in chamadas[1::2]] == [
        (["vetorial"], False),
        (None, False),
        (None, True),
    ]
    assert medidas["vetorial"][0]["mrr@10"] == 0.5
    assert medidas["híbrida + re-rank"][0]["mrr@10"] == 1.0
    assert medidas["híbrida"][0]["recall@5"] == 1.0
