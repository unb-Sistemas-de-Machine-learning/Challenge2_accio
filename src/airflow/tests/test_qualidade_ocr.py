import json
from datetime import UTC, date, datetime
from unittest.mock import MagicMock

import pytest

from tarefas.qualidade_ocr import (
    ACIMA_DO_LIMITE,
    DADOS_INSUFICIENTES,
    DENTRO_DO_LIMITE,
    RetreinoSugerido,
    avaliar_situacao,
    calcular_metricas,
    coletar,
    gravar_relatorio,
    janela_do_dia_anterior,
    montar_relatorio,
    verificar_limite,
    verificar_qualidade,
)

INICIO = datetime(2026, 12, 4, tzinfo=UTC)
FIM = datetime(2026, 12, 5, tzinfo=UTC)


def conexao_com_resultados(*resultados):
    conexao = MagicMock()
    cursor = conexao.cursor.return_value.__enter__.return_value
    cursor.fetchall.side_effect = list(resultados)
    return conexao, cursor


def test_coletar_junta_as_consultas_em_dados_serializaveis():
    conexao, _ = conexao_com_resultados(
        [{"id": 1, "data": date(2026, 12, 3), "chave_acesso": None}],
        [{"id": 10, "nota_id": 1, "origem": "ocr"}],
        [{"nota_id": 1, "item_nota_id": 10, "campo": "descricao"}],
        [{"data": None, "ids": [1, 2]}],
        [{"id": 7}],
    )

    dados = coletar(conexao, INICIO, FIM)

    assert dados == {
        "inicio": "2026-12-04T00:00:00+00:00",
        "fim": "2026-12-05T00:00:00+00:00",
        "notas": [{"id": 1, "data": "2026-12-03", "chave_acesso": None}],
        "itens": [{"id": 10, "nota_id": 1, "origem": "ocr"}],
        "correcoes": [{"nota_id": 1, "item_nota_id": 10, "campo": "descricao"}],
        "repetidas": [{"data": None, "ids": [1, 2]}],
        "rascunhos_parados": [7],
    }


def test_coletar_so_le_e_usa_a_janela_como_parametro():
    conexao, cursor = conexao_com_resultados([], [], [], [], [])

    coletar(conexao, INICIO, FIM)

    for chamada in cursor.execute.call_args_list:
        sql, parametros = chamada.args
        assert sql.lstrip().upper().startswith("SELECT")
        assert parametros["inicio"] == INICIO
        assert parametros["fim"] == FIM
        assert parametros["limite_rascunho"] == datetime(2026, 12, 3, tzinfo=UTC)
    assert cursor.execute.call_count == 5


def nota(id_, data="2026-12-03", chave=None):
    return {"id": id_, "data": data, "chave_acesso": chave}


def item(id_, nota_id, origem="ocr"):
    return {"id": id_, "nota_id": nota_id, "origem": origem}


def correcao(nota_id, item_nota_id, campo):
    return {"nota_id": nota_id, "item_nota_id": item_nota_id, "campo": campo}


def dados(notas=(), itens=(), correcoes=()):
    return {"notas": list(notas), "itens": list(itens), "correcoes": list(correcoes)}


def test_janela_vazia_nao_divide_por_zero():
    metricas = calcular_metricas(dados())

    assert metricas["notas_confirmadas"] == 0
    assert metricas["taxa_itens_corrigidos"] is None
    assert metricas["notas_100_corretas"] == {"notas": 0, "taxa": None}


def test_nota_sem_correcao_conta_como_100_corretas():
    metricas = calcular_metricas(dados([nota(1)], [item(10, 1), item(11, 1)]))

    assert metricas["itens_lidos_pelo_ocr"] == 2
    assert metricas["taxa_itens_corrigidos"] == 0
    assert metricas["notas_100_corretas"] == {"notas": 1, "taxa": 1.0}


def test_item_com_duas_correcoes_conta_uma_vez():
    metricas = calcular_metricas(
        dados(
            [nota(1)],
            [item(10, 1), item(11, 1), item(12, 1), item(13, 1)],
            [correcao(1, 10, "descricao"), correcao(1, 10, "quantidade")],
        )
    )

    assert metricas["itens_corrigidos"] == 1
    assert metricas["taxa_itens_corrigidos"] == 0.25
    assert metricas["itens_por_campo"]["descricao"] == {"itens": 1, "taxa": 0.25}
    assert metricas["itens_por_campo"]["quantidade"] == {"itens": 1, "taxa": 0.25}
    assert metricas["itens_por_campo"]["unidade"] == {"itens": 0, "taxa": 0.0}


def test_removido_conta_como_corrigido_e_adicionado_nao():
    metricas = calcular_metricas(
        dados(
            [nota(1)],
            [item(10, 1), item(11, 1), item(20, 1, origem="usuario")],
            [correcao(1, 11, "removido"), correcao(1, 20, "adicionado")],
        )
    )

    assert metricas["itens_lidos_pelo_ocr"] == 2
    assert metricas["itens_corrigidos"] == 1
    assert metricas["itens_por_campo"]["removido"] == {"itens": 1, "taxa": 0.5}
    assert metricas["itens_adicionados"] == {"itens": 1, "taxa": 0.5}
    assert metricas["notas_100_corretas"]["notas"] == 0


def test_correcao_de_data_ou_chave_tira_a_nota_das_100_corretas():
    metricas = calcular_metricas(
        dados(
            [nota(1), nota(2), nota(3)],
            [item(10, 1), item(11, 2), item(12, 3)],
            [correcao(1, None, "data"), correcao(2, None, "chave_acesso")],
        )
    )

    assert metricas["taxa_itens_corrigidos"] == 0
    assert metricas["notas_por_campo"]["data"] == {"notas": 1, "taxa": 0.3333}
    assert metricas["notas_por_campo"]["chave_acesso"] == {"notas": 1, "taxa": 0.3333}
    assert metricas["notas_100_corretas"] == {"notas": 1, "taxa": 0.3333}


def test_verificar_qualidade_lista_repetidas_campos_vazios_e_rascunhos():
    entrada = dados([nota(1, data=None), nota(2, chave="1" * 44), nota(3)])
    entrada["repetidas"] = [{"data": "2026-12-03", "ids": [2, 5]}]
    entrada["rascunhos_parados"] = [7]

    assert verificar_qualidade(entrada) == {
        "notas_repetidas": [{"data": "2026-12-03", "ids": [2, 5]}],
        "notas_sem_data": [1],
        "notas_sem_chave_acesso": [1, 3],
        "rascunhos_parados": {"dias": 2, "notas": [7]},
    }


def test_verificar_qualidade_sem_problemas_devolve_listas_vazias():
    entrada = dados([nota(1, chave="1" * 44)])
    entrada["repetidas"] = []
    entrada["rascunhos_parados"] = []

    qualidade = verificar_qualidade(entrada)

    assert qualidade["notas_repetidas"] == []
    assert qualidade["notas_sem_data"] == []
    assert qualidade["notas_sem_chave_acesso"] == []
    assert qualidade["rascunhos_parados"]["notas"] == []


def metricas_com(notas_confirmadas, taxa):
    return {"notas_confirmadas": notas_confirmadas, "taxa_itens_corrigidos": taxa}


@pytest.mark.parametrize(
    ("notas_confirmadas", "taxa", "situacao"),
    [
        (5, 0.2, DENTRO_DO_LIMITE),
        (5, 0.3, DENTRO_DO_LIMITE),
        (5, 0.31, ACIMA_DO_LIMITE),
        (4, 0.9, DADOS_INSUFICIENTES),
        (0, None, DADOS_INSUFICIENTES),
    ],
)
def test_avaliar_situacao(notas_confirmadas, taxa, situacao):
    assert avaliar_situacao(metricas_com(notas_confirmadas, taxa), 0.3, 5) == situacao


def relatorio_de_exemplo():
    entrada = dados(
        [nota(1), nota(2, data=None)],
        [item(10, 1), item(11, 1), item(12, 2), item(20, 2, origem="usuario")],
        [correcao(1, 10, "descricao"), correcao(2, 20, "adicionado")],
    )
    entrada.update(
        inicio="2026-12-04T00:00:00+00:00",
        fim="2026-12-05T00:00:00+00:00",
        repetidas=[{"data": None, "ids": [3, 4]}],
        rascunhos_parados=[7],
    )
    return montar_relatorio(
        entrada, calcular_metricas(entrada), verificar_qualidade(entrada), 0.3, 1
    )


def test_montar_relatorio_junta_janela_limite_situacao_e_resultados():
    relatorio = relatorio_de_exemplo()

    assert relatorio["dia"] == "2026-12-04"
    assert relatorio["janela"] == {
        "inicio": "2026-12-04T00:00:00+00:00",
        "fim": "2026-12-05T00:00:00+00:00",
    }
    assert relatorio["limite"] == {"taxa_itens_corrigidos": 0.3, "minimo_notas": 1}
    assert relatorio["situacao"] == ACIMA_DO_LIMITE
    assert relatorio["metricas"]["taxa_itens_corrigidos"] == 0.3333
    assert relatorio["qualidade"]["notas_sem_data"] == [2]


def test_gravar_relatorio_escreve_json_e_markdown(tmp_path):
    relatorio = relatorio_de_exemplo()

    caminhos = gravar_relatorio(relatorio, tmp_path / "qualidade_ocr")

    assert [c.name for c in caminhos] == [
        "relatorio_2026-12-04.json",
        "relatorio_2026-12-04.md",
    ]
    assert json.loads(caminhos[0].read_text(encoding="utf-8")) == relatorio
    markdown = caminhos[1].read_text(encoding="utf-8")
    assert "# Qualidade do OCR em 2026-12-04" in markdown
    assert "Acima do limite: avaliar retreino do OCR" in markdown
    assert "| Itens corrigidos | 1 (33,3%) |" in markdown
    assert "Notas repetidas: 3, 4 (sem data)" in markdown
    assert "Rascunhos parados há mais de 2 dias: 7" in markdown


def test_reexecutar_o_mesmo_dia_sobrescreve(tmp_path):
    relatorio = relatorio_de_exemplo()
    gravar_relatorio(relatorio, tmp_path)
    relatorio["situacao"] = DENTRO_DO_LIMITE

    gravar_relatorio(relatorio, tmp_path)

    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "relatorio_2026-12-04.json",
        "relatorio_2026-12-04.md",
    ]
    gravado = json.loads(
        (tmp_path / "relatorio_2026-12-04.json").read_text(encoding="utf-8")
    )
    assert gravado["situacao"] == DENTRO_DO_LIMITE


def test_verificar_limite_falha_com_mensagem_de_retreino_acima_do_limite():
    relatorio = relatorio_de_exemplo()

    with pytest.raises(RetreinoSugerido) as erro:
        verificar_limite(relatorio)

    mensagem = str(erro.value)
    assert (
        "33,3% dos itens lidos pelo OCR foram corrigidos (1 de 3, em 2 notas)"
        in mensagem
    )
    assert "acima do limite de 30,0%" in mensagem
    assert "relatorio_2026-12-04.md" in mensagem


@pytest.mark.parametrize("situacao", [DENTRO_DO_LIMITE, DADOS_INSUFICIENTES])
def test_verificar_limite_passa_nas_outras_situacoes(situacao):
    relatorio = relatorio_de_exemplo()
    relatorio["situacao"] = situacao

    assert verificar_limite(relatorio) == situacao


@pytest.mark.parametrize(
    "referencia",
    [
        datetime(2026, 12, 5, tzinfo=UTC),
        datetime(2026, 12, 5, 3, 55, tzinfo=UTC),
        datetime(2026, 12, 5, 23, 59, tzinfo=UTC),
    ],
)
def test_janela_e_o_dia_anterior_completo_em_utc(referencia):
    assert janela_do_dia_anterior(referencia) == (
        datetime(2026, 12, 4, tzinfo=UTC),
        datetime(2026, 12, 5, tzinfo=UTC),
    )


def test_markdown_mantem_a_ordem_dos_campos_mesmo_com_chaves_embaralhadas(tmp_path):
    relatorio = relatorio_de_exemplo()
    por_campo = relatorio["metricas"]["itens_por_campo"]
    relatorio["metricas"]["itens_por_campo"] = dict(reversed(list(por_campo.items())))

    _, markdown = gravar_relatorio(relatorio, tmp_path)

    texto = markdown.read_text(encoding="utf-8")
    posicoes = [
        texto.index(f"Itens com `{c}`") for c in ("descricao", "quantidade", "unidade")
    ]
    assert posicoes == sorted(posicoes)
