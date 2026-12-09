from receitas.classificacao import (
    aplicar_classificacao,
    classificar_receitas,
    interpretar_classificacao,
    receitas_pendentes,
)
from receitas.esquema import aplicar_esquema

HASH_A, HASH_B = "a" * 64, "b" * 64


class LLMFalso:
    modelo = "falso"

    def __init__(self, resposta):
        self.resposta = resposta
        self.chamadas = 0

    def pedir_json(self, sistema, usuario, max_tokens=8000):
        self.chamadas += 1
        return self.resposta


def item(i=0, **campos):
    return {
        "i": i,
        "culinaria": "italian",
        "categoria": "dinner",
        "tempo_min": 45,
        "porcoes": 6,
    } | campos


def test_interpreta_resposta_valida():
    [linha] = interpretar_classificacao({"receitas": [item()]}, [HASH_A])

    assert linha == {
        "hash": HASH_A,
        "culinaria": "italian",
        "categoria": "dinner",
        "tempo_min": 45,
        "porcoes": 6,
    }


def test_normaliza_caixa_e_descarta_valor_fora_da_lista():
    resposta = {"receitas": [item(culinaria=" Italian ", categoria="brunch")]}

    [linha] = interpretar_classificacao(resposta, [HASH_A])

    assert (linha["culinaria"], linha["categoria"]) == ("italian", None)


def test_descarta_numeros_implausiveis():
    resposta = {"receitas": [item(tempo_min=0, porcoes=True), item(1, porcoes=7.6)]}

    primeira, segunda = interpretar_classificacao(resposta, [HASH_A, HASH_B])

    assert (primeira["tempo_min"], primeira["porcoes"]) == (None, None)
    assert segunda["porcoes"] == 8


def test_usa_o_indice_e_ignora_indice_invalido_ou_item_vazio():
    resposta = {
        "receitas": [
            item(5),
            item(True),
            "lixo",
            {"i": 1, "culinaria": "klingon"},
            item(0, culinaria="mexican"),
        ]
    }

    [linha] = interpretar_classificacao(resposta, [HASH_A, HASH_B])

    assert (linha["hash"], linha["culinaria"]) == (HASH_A, "mexican")


def test_aceita_resposta_sem_receitas():
    assert interpretar_classificacao({}, [HASH_A]) == []


def preparar_banco(conexao):
    aplicar_esquema(conexao)
    for hash_ in (HASH_A, HASH_B):
        conexao.execute(
            "INSERT INTO receitas (hash, uid_origem, fonte, link, titulo, descricao,"
            " ingredientes_texto, ner_texto, instrucoes)"
            " VALUES (%s, 'u', '', '', 't', '', 'x', 'pasta, tomato', 'Boil.')",
            (hash_,),
        )


def test_classifica_aplica_e_nao_repete(conexao):
    preparar_banco(conexao)
    llm = LLMFalso({"receitas": [item(0), item(1, culinaria="mexican", porcoes=4)]})

    primeiro = classificar_receitas(conexao, llm)
    segundo = classificar_receitas(conexao, llm)

    assert (primeiro.pedidas, primeiro.classificadas, primeiro.aplicadas) == (2, 2, 2)
    assert (segundo.pedidas, segundo.aplicadas, llm.chamadas) == (0, 0, 1)
    linhas = conexao.execute(
        "SELECT culinaria, categoria, tempo_min, porcoes FROM receitas ORDER BY hash"
    ).fetchall()
    assert linhas == [("italian", "dinner", 45, 6), ("mexican", "dinner", 45, 4)]


def test_receita_sem_resposta_continua_pendente(conexao):
    preparar_banco(conexao)
    llm = LLMFalso({"receitas": [item(0)]})

    relatorio = classificar_receitas(conexao, llm)

    assert (relatorio.classificadas, relatorio.sem_resposta) == (1, 1)
    assert [r["hash"] for r in receitas_pendentes(conexao)] == [HASH_B]


def test_aplicar_recupera_receita_recarregada(conexao):
    preparar_banco(conexao)
    classificar_receitas(conexao, LLMFalso({"receitas": [item(0), item(1)]}))
    conexao.execute("UPDATE receitas SET culinaria = NULL, porcoes = NULL")

    assert aplicar_classificacao(conexao) == 2
