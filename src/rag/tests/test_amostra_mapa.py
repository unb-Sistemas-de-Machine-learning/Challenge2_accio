import pytest

from receitas.amostra_mapa import COLUNAS, acuracia, escrever


def folha(tmp_path, respostas):
    caminho = tmp_path / "amostra.csv"
    escrever(
        [
            dict.fromkeys(COLUNAS, "") | {"alimento_correto": a, "pesos_plausiveis": p}
            for a, p in respostas
        ],
        caminho,
    )
    return caminho


def test_calcula_acuracia_das_duas_colunas(tmp_path):
    caminho = folha(
        tmp_path, [("sim", "sim"), ("nao", "sim"), ("Sim", "nao"), ("sim", "sim")]
    )

    assert acuracia(caminho) == {"alimento_correto": 0.75, "pesos_plausiveis": 0.75}


def test_falha_se_alguma_linha_nao_foi_conferida(tmp_path):
    with pytest.raises(ValueError, match="alimento_correto"):
        acuracia(folha(tmp_path, [("sim", "sim"), ("", "sim")]))
