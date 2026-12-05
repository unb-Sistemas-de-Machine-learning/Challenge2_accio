from receitas.esquema import aplicar_esquema
from receitas.nutricao_llm import (
    em_lotes,
    estimar_acucar,
    interpretar_acucar,
    interpretar_mapa,
    mapear_ingredientes,
    nomes_pendentes,
)


class LLMFalso:
    modelo = "falso"

    def __init__(self, resposta):
        self.resposta = resposta
        self.chamadas = 0

    def pedir_json(self, sistema, usuario, max_tokens=8000):
        self.chamadas += 1
        return self.resposta


def item(nome="egg", taco_id=1, **campos):
    return {
        "nome": nome,
        "taco_id": taco_id,
        "gramas_por_xicara": 243,
        "gramas_por_unidade": 50,
        "por_100g": None,
    } | campos


def test_divide_em_lotes():
    assert em_lotes([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]


def test_mapa_com_correspondencia_ignora_estimativa():
    resposta = {"itens": [item(por_100g={"kcal": 150})]}

    [linha] = interpretar_mapa(resposta, ["egg"], {1})

    assert linha["alimento_id"] == 1
    assert linha["gramas_por_unidade"] == 50
    assert linha["kcal"] is None


def test_mapa_sem_correspondencia_guarda_estimativa_plausivel():
    estimativa = {"kcal": 288, "proteina_g": 0, "gordura_g": 0, "carboidrato_g": 2000}
    resposta = {"itens": [item("vanilla", taco_id=None, por_100g=estimativa)]}

    [linha] = interpretar_mapa(resposta, ["vanilla"], {1})

    assert linha["alimento_id"] is None
    assert (linha["kcal"], linha["proteina_g"]) == (288, 0)
    assert linha["carboidrato_g"] is None


def test_mapa_descarta_nome_nao_pedido_e_id_inexistente():
    resposta = {"itens": [item("intruso"), item("egg", taco_id=999), "lixo"]}

    [linha] = interpretar_mapa(resposta, ["egg"], {1})

    assert linha["nome"] == "egg"
    assert linha["alimento_id"] is None


def test_mapa_aceita_resposta_sem_itens():
    assert interpretar_mapa({}, ["egg"], {1}) == []


def test_acucar_descarta_valor_implausivel():
    resposta = {"alimentos": [{"id": 1, "acucar_g": 4.7}, {"id": 2, "acucar_g": -1}]}

    linhas = interpretar_acucar(resposta, {1, 2})

    assert [linha["id"] for linha in linhas] == [1]


def preparar_banco(conexao):
    aplicar_esquema(conexao)
    conexao.execute(
        "INSERT INTO alimentos_nutricao (id, nome, categoria, kcal, proteina_g)"
        " VALUES (1, 'Ovo', 'Ovos', 143, 13), (2, 'Leite', 'Leites', NULL, 3)"
    )
    conexao.execute(
        "INSERT INTO receitas (hash, uid_origem, fonte, link, titulo, descricao,"
        " ingredientes_texto, ner_texto, instrucoes, ingredientes)"
        " VALUES (repeat('a', 64), 'u', '', '', 't', '', 'x', '', 'x',"
        ' \'[{"nome": "egg"}, {"nome": "vanilla"}, {"nome": null}]\')'
    )


def test_mapear_grava_e_nao_repete_nomes_ja_mapeados(conexao):
    preparar_banco(conexao)
    llm = LLMFalso({"itens": [item("egg"), item("vanilla", taco_id=None)]})

    primeiro = mapear_ingredientes(conexao, llm)
    segundo = mapear_ingredientes(conexao, llm)

    assert (primeiro.pedidos, primeiro.mapeados, primeiro.sem_correspondencia) == (
        2,
        1,
        1,
    )
    assert (segundo.pedidos, llm.chamadas) == (0, 1)
    assert nomes_pendentes(conexao) == []


def test_estimar_acucar_preenche_so_o_que_falta(conexao):
    preparar_banco(conexao)
    llm = LLMFalso(
        {
            "alimentos": [
                {"id": 1, "acucar_g": 0.4, "kcal": 999},
                {"id": 2, "acucar_g": 4.7, "kcal": 61},
            ]
        }
    )

    assert estimar_acucar(conexao, llm) == 2

    linhas = conexao.execute(
        "SELECT id, kcal, acucar_g, nutrientes_estimados FROM alimentos_nutricao ORDER BY id"
    ).fetchall()
    assert [(i, float(k), float(a), e) for i, k, a, e in linhas] == [
        (1, 143, 0.4, False),
        (2, 61, 4.7, True),
    ]
