from receitas.carga import carregar
from receitas.esquema import aplicar_esquema


def linha(nome, ner="egg"):
    return {
        "uid": nome,
        "name": nome,
        "description": "",
        "link": "",
        "ner": ner,
        "ingredients": "1.0 egg",
        "steps": "boil the egg .",
    }


def titulos(conexao, condicao, parametro):
    consulta = f"SELECT titulo FROM receitas WHERE {condicao} ORDER BY titulo"
    return [titulo for (titulo,) in conexao.execute(consulta, (parametro,))]


def test_cria_os_tres_indices_e_pode_ser_reaplicado(conexao):
    aplicar_esquema(conexao)
    aplicar_esquema(conexao)

    indices = dict(
        conexao.execute(
            "SELECT indexname, indexdef FROM pg_indexes "
            "WHERE schemaname = current_schema() AND tablename = 'receitas'"
        ).fetchall()
    )

    assert "USING gin (tsv)" in indices["receitas_tsv_idx"]
    assert "gin_trgm_ops" in indices["receitas_titulo_trgm_idx"]
    assert "USING hnsw" in indices["receitas_embedding_idx"]


def test_busca_por_palavra_casa_variacoes_no_titulo_e_nos_ingredientes(conexao):
    aplicar_esquema(conexao)
    carregar(conexao, [linha("tomato soup", "tomatoes"), linha("cake", "eggs")])

    condicao = "tsv @@ websearch_to_tsquery('english', %s)"

    assert titulos(conexao, condicao, "egg") == ["cake"]
    assert titulos(conexao, condicao, "tomatoes") == ["tomato soup"]


def test_tsv_acompanha_a_mudanca_do_texto(conexao):
    aplicar_esquema(conexao)
    carregar(conexao, [linha("cake", "eggs")])

    conexao.execute("UPDATE receitas SET ner_texto = 'milk'")

    condicao = "tsv @@ websearch_to_tsquery('english', %s)"
    assert titulos(conexao, condicao, "milk") == ["cake"]
    assert titulos(conexao, condicao, "egg") == []


def test_busca_aproximada_tolera_um_erro_com_o_limite_padrao(conexao):
    aplicar_esquema(conexao)
    carregar(conexao, [linha("chicken fried rice"), linha("chocolate cake")])

    assert titulos(conexao, "%s <%% titulo", "chiken fried rice") == [
        "chicken fried rice"
    ]


def test_dois_erros_so_passam_com_limite_menor_que_o_padrao(conexao):
    aplicar_esquema(conexao)
    carregar(conexao, [linha("chicken fried rice"), linha("chocolate cake")])
    condicao = "%s <%% titulo"

    assert titulos(conexao, condicao, "chiken fryed rice") == []

    conexao.execute("SET pg_trgm.word_similarity_threshold = 0.4")
    assert titulos(conexao, condicao, "chiken fryed rice") == ["chicken fried rice"]
