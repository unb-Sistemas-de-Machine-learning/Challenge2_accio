from receitas.carga import DUPLICADA, carregar, ler_csv, preparar_lote
from receitas.esquema import aplicar_esquema


def linha(nome="boiled egg", **campos):
    return {
        "uid": nome,
        "name": nome,
        "description": "an egg",
        "link": "",
        "ner": "egg",
        "ingredients": "1.0 egg",
        "steps": "boil the egg .",
    } | campos


def test_le_csv_separado_por_tabulacao(tmp_path):
    caminho = tmp_path / "receitas.csv"
    caminho.write_text('uid\tname\nu1\t"egg\ttoast"\n', encoding="utf-8")

    assert list(ler_csv(caminho)) == [{"uid": "u1", "name": "egg\ttoast"}]


def test_lote_conta_descartes_e_duplicadas():
    linhas = [linha(), linha(), linha("vazia", ingredients="none none")]

    receitas, relatorio = preparar_lote(linhas)

    assert len(receitas) == 1
    assert relatorio.lidas == 3
    assert relatorio.descartadas == {DUPLICADA: 1, "sem_ingredientes": 1}


def test_resumo_vira_dicionario_simples():
    _, relatorio = preparar_lote([linha(), linha()])

    resumo = relatorio.resumo()

    assert resumo["lidas"] == 2
    assert type(resumo["descartadas"]) is dict
    assert resumo["descartadas"] == {DUPLICADA: 1}


def test_carregar_duas_vezes_nao_duplica(conexao):
    aplicar_esquema(conexao)
    linhas = [linha("a"), linha("b")]

    primeira = carregar(conexao, linhas)
    segunda = carregar(conexao, linhas)

    assert (primeira.inseridas, primeira.total_no_banco) == (2, 2)
    assert (segunda.inseridas, segunda.atualizadas, segunda.inalteradas) == (0, 0, 2)
    assert segunda.total_no_banco == 2


def test_carregar_atualiza_receita_que_mudou(conexao):
    aplicar_esquema(conexao)
    carregar(conexao, [linha()])

    relatorio = carregar(conexao, [linha(steps="fry the egg .")])

    assert (relatorio.inseridas, relatorio.atualizadas) == (0, 1)
    instrucoes = conexao.execute("SELECT instrucoes FROM receitas").fetchall()
    assert instrucoes == [("fry the egg .",)]


def test_carregar_grava_ingredientes_padronizados(conexao):
    aplicar_esquema(conexao)

    carregar(conexao, [linha(ingredients="2 cups milk, 1.0 egg", ner="milk, egg")])

    (ingredientes,) = conexao.execute("SELECT ingredientes FROM receitas").fetchone()
    assert [(i["quantidade"], i["unidade"], i["nome"]) for i in ingredientes] == [
        (2.0, "cup", "milk"),
        (1.0, None, "egg"),
    ]


def test_receita_alterada_volta_a_ficar_pendente_de_enriquecimento(conexao):
    aplicar_esquema(conexao)
    carregar(conexao, [linha("a"), linha("b")])
    conexao.execute("UPDATE receitas SET enriquecido_em = now()")

    carregar(conexao, [linha("a", steps="fry the egg ."), linha("b")])

    pendentes = conexao.execute(
        "SELECT titulo FROM receitas WHERE enriquecido_em IS NULL"
    ).fetchall()
    assert pendentes == [("a",)]
