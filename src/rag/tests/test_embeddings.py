import pytest

from receitas.carga import carregar
from receitas.embeddings import DIMENSAO, gerar_embeddings, para_vetor_sql
from receitas.esquema import aplicar_esquema


class CodificadorFalso:
    def __init__(self):
        self.textos = []

    def __call__(self, textos):
        self.textos += textos
        return [[1.0] + [0.0] * (DIMENSAO - 1) for _ in textos]


def linha(nome, **campos):
    return {
        "uid": nome,
        "name": nome,
        "description": "",
        "link": "",
        "ner": "egg",
        "ingredients": "1.0 egg",
        "steps": "boil the egg .",
    } | campos


def sem_vetor(conexao):
    consulta = "SELECT count(*) FROM receitas WHERE embedding IS NULL"
    return conexao.execute(consulta).fetchone()[0]


def test_recusa_vetor_com_dimensao_errada():
    with pytest.raises(ValueError, match="dimensões"):
        para_vetor_sql([1.0, 2.0])


def test_gera_vetor_para_todas_em_varios_lotes(conexao):
    aplicar_esquema(conexao)
    carregar(conexao, [linha("a"), linha("b"), linha("c")])
    codificar = CodificadorFalso()

    assert gerar_embeddings(conexao, codificar, tamanho_do_lote=2) == 3
    assert sem_vetor(conexao) == 0
    assert codificar.textos == ["a. egg", "b. egg", "c. egg"]


def test_nao_gera_de_novo_o_que_nao_mudou(conexao):
    aplicar_esquema(conexao)
    carregar(conexao, [linha("a")])
    gerar_embeddings(conexao, CodificadorFalso())

    assert gerar_embeddings(conexao, CodificadorFalso()) == 0


def test_refaz_o_vetor_quando_o_texto_muda(conexao):
    aplicar_esquema(conexao)
    carregar(conexao, [linha("a"), linha("b")])
    gerar_embeddings(conexao, CodificadorFalso())
    conexao.execute("UPDATE receitas SET ner_texto = 'milk' WHERE titulo = 'b'")
    codificar = CodificadorFalso()

    assert gerar_embeddings(conexao, codificar) == 1
    assert codificar.textos == ["b. milk"]


def test_vetores_incompletos_nao_sao_gravados(conexao):
    aplicar_esquema(conexao)
    carregar(conexao, [linha("a"), linha("b")])

    with pytest.raises(ValueError):
        gerar_embeddings(conexao, lambda textos: [[0.0] * DIMENSAO])

    assert sem_vetor(conexao) == 2
