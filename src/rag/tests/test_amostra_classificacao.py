import pytest

from receitas.amostra_classificacao import (
    COLUNAS,
    CRITERIOS,
    acuracia,
    escrever,
    sortear_amostra,
)
from receitas.esquema import aplicar_esquema


def folha(tmp_path, respostas):
    caminho = tmp_path / "amostra.csv"
    escrever(
        [dict.fromkeys(COLUNAS, "") | dict(zip(CRITERIOS, r)) for r in respostas],
        caminho,
    )
    return caminho


def test_calcula_acuracia_de_cada_criterio(tmp_path):
    caminho = folha(
        tmp_path,
        [("sim", "sim", "nao", "sim"), ("nao", "Sim", "sim", "sim")],
    )

    assert acuracia(caminho) == {
        "culinaria_correta": 0.5,
        "categoria_correta": 1.0,
        "tempo_plausivel": 0.5,
        "porcoes_plausiveis": 1.0,
    }


def test_falha_se_alguma_linha_nao_foi_conferida(tmp_path):
    with pytest.raises(ValueError, match="tempo_plausivel"):
        acuracia(folha(tmp_path, [("sim", "sim", "", "sim")]))


def test_sorteia_so_receitas_classificadas(conexao):
    aplicar_esquema(conexao)
    conexao.execute(
        "INSERT INTO receitas (hash, uid_origem, fonte, titulo, ingredientes_texto,"
        " ner_texto, instrucoes, culinaria, categoria, tempo_min, porcoes) VALUES"
        " (repeat('a', 64), 'u', '', 'lasagna', 'x', 'pasta', 'x',"
        "  'italian', 'dinner', 60, 8),"
        " (repeat('b', 64), 'u', '', 'sem classe', 'x', '', 'x',"
        "  NULL, NULL, NULL, NULL)"
    )

    [linha] = sortear_amostra(conexao)

    assert tuple(linha) == COLUNAS
    assert (linha["titulo"], linha["porcoes"]) == ("lasagna", 8)
    assert linha["culinaria_correta"] == ""
