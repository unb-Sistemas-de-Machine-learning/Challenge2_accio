import pytest

from receitas.amostra_mapa import COLUNAS, acuracia, escrever, sortear_amostra
from receitas.esquema import aplicar_esquema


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


def test_amostra_traz_as_colunas_de_conferencia_vazias(conexao):
    aplicar_esquema(conexao)
    conexao.execute(
        "INSERT INTO mapa_ingredientes (nome, gramas_por_xicara, kcal, modelo)"
        " VALUES ('vanilla', 208, 288, 'teste')"
    )
    conexao.execute(
        "INSERT INTO receitas (hash, uid_origem, fonte, titulo, ingredientes_texto,"
        " ner_texto, instrucoes, ingredientes) VALUES (repeat('a', 64), 'u', '', 't',"
        """ 'x', '', 'x', '[{"nome": "vanilla"}]')"""
    )

    [linha] = sortear_amostra(conexao)

    assert tuple(linha) == COLUNAS
    assert linha["alimento_taco"] == "(estimativa do LLM)"
    assert linha["alimento_correto"] == ""
