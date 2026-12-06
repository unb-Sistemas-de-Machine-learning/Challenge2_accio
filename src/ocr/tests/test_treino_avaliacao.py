import pytest

from gerador.lote import gerar_lote
from treino.avaliacao import Metricas, avaliar, decidir, distancia_de_edicao
from treino.dados import ler_lote
from treino.formato import nota_para_tokens

CHAVE = "5325" * 11


def _item(descricao: str, quantidade=1.0) -> dict:
    return {"descricao": descricao, "quantidade": quantidade, "unidade": "UN"}


def _nota(*descricoes: str, data="2026-01-21", chave=CHAVE) -> dict:
    return {
        "data": data,
        "itens": [_item(d) for d in descricoes],
        "chave_acesso": chave,
    }


def test_previsao_perfeita_tem_todas_as_metricas_em_100_por_cento():
    esperados = [_nota("A", "B"), _nota("C")]

    metricas = avaliar([nota_para_tokens(n) for n in esperados], esperados)

    assert metricas.notas == 2
    assert metricas.json_valido == 1.0
    assert metricas.itens_lidos == 1.0
    assert metricas.data_correta == 1.0
    assert metricas.chave_correta == 1.0


def test_saida_quebrada_zera_a_nota_mas_conta_como_esperada():
    esperados = [_nota("A", "B"), _nota("C", "D")]
    previstos = [nota_para_tokens(esperados[0]), "<s_data>"]

    metricas = avaliar(previstos, esperados)

    assert metricas.json_valido == 0.5
    assert metricas.itens_lidos == 0.5
    assert metricas.data_correta == 0.5


def test_item_faltando_ou_errado_reduz_so_a_leitura_de_itens():
    esperado = _nota("A", "B", "C", "D")
    previsto = nota_para_tokens(_nota("A", "B", "X"))

    metricas = avaliar([previsto], [esperado])

    assert metricas.json_valido == 1.0
    assert metricas.itens_lidos == 0.5
    assert metricas.data_correta == 1.0


def test_ordem_dos_itens_nao_importa_e_repetidos_contam_uma_vez_cada():
    esperado = _nota("A", "A", "B")

    assert (
        avaliar([nota_para_tokens(_nota("B", "A", "A"))], [esperado]).itens_lidos == 1.0
    )
    assert avaliar(
        [nota_para_tokens(_nota("A", "B"))], [esperado]
    ).itens_lidos == pytest.approx(2 / 3)


def test_data_e_chave_erradas_sao_medidas_separadamente():
    esperado = _nota("A")
    previsto = nota_para_tokens(_nota("A", data="2026-01-22", chave="1111" * 11))

    metricas = avaliar([previsto], [esperado])

    assert metricas.json_valido == 1.0
    assert metricas.data_correta == 0.0
    assert metricas.chave_correta == 0.0


@pytest.mark.parametrize(
    ("json_valido", "itens_lidos", "esperado"),
    [
        (0.90, 0.50, True),
        (1.0, 1.0, True),
        (0.85, 0.90, False),
        (1.0, 0.45, False),
        (0.0, 0.0, False),
    ],
)
def test_decisao_segue_o_criterio_de_90_e_50_por_cento(
    json_valido, itens_lidos, esperado
):
    metricas = Metricas(
        notas=20,
        json_valido=json_valido,
        json_estrito=json_valido,
        itens_lidos=itens_lidos,
        itens_proximos=itens_lidos,
        data_correta=1.0,
        chave_correta=1.0,
    )

    assert decidir(metricas) is esperado


def test_listas_de_tamanhos_diferentes_sao_recusadas():
    with pytest.raises(ValueError):
        avaliar(["x"], [_nota("A"), _nota("B")])


def test_le_o_lote_gerado_e_o_modelo_perfeito_acerta_tudo(tmp_path):
    gerar_lote(tmp_path, 5, semente_inicial=40)

    amostras = ler_lote(tmp_path)
    esperados = [a.rotulo for a in amostras]
    metricas = avaliar([nota_para_tokens(r) for r in esperados], esperados)

    assert len(amostras) == 5
    assert all(a.imagem.is_file() for a in amostras)
    assert metricas.json_valido == metricas.itens_lidos == 1.0
    assert metricas.data_correta == metricas.chave_correta == 1.0


def test_nota_com_virgula_decimal_e_chave_ruim_conta_no_tolerante_mas_nao_no_estrito():
    esperado = _nota("A", "B")
    previsto = nota_para_tokens(
        {**esperado, "itens": [_item("A", 2.0), _item("B")], "chave_acesso": CHAVE[:-1]}
    ).replace("<s_quantidade>2</s_quantidade>", "<s_quantidade>2,000</s_quantidade>")

    metricas = avaliar([previsto], [esperado])

    assert metricas.json_estrito == 0.0
    assert metricas.json_valido == 1.0
    assert metricas.itens_lidos == 1.0
    assert metricas.chave_correta == 0.0


@pytest.mark.parametrize(
    ("a", "b", "esperado"),
    [
        ("", "", 0),
        ("abc", "abc", 0),
        ("AMERICANA", "AMRICANA", 1),
        ("900ML", "900AL", 1),
        ("kitten", "sitting", 3),
        ("", "abc", 3),
    ],
)
def test_distancia_de_edicao(a, b, esperado):
    assert distancia_de_edicao(a, b) == esperado


def test_item_com_erro_de_uma_letra_conta_como_proximo_mas_nao_como_lido():
    esperado = _nota("ALFACE AMERICANA", "PAO FRANCES")
    previsto = nota_para_tokens(_nota("ALFACE AMRICANA", "PAO FRANCES"))

    metricas = avaliar([previsto], [esperado])

    assert metricas.itens_lidos == 0.5
    assert metricas.itens_proximos == 1.0


def test_item_muito_diferente_nao_e_proximo():
    esperado = _nota("ALFACE AMERICANA")
    previsto = nota_para_tokens(_nota("MORANGO CONGELADO"))

    assert avaliar([previsto], [esperado]).itens_proximos == 0.0


def test_um_item_previsto_so_casa_com_um_esperado():
    esperado = _nota("OLEO SOJA", "OLEO SOJA")
    previsto = nota_para_tokens(_nota("OLEO SOJ"))

    assert avaliar([previsto], [esperado]).itens_proximos == 0.5


def test_quantidade_e_unidade_sao_medidas_so_nos_itens_com_descricao_certa():
    esperado = {
        "data": "2026-01-21",
        "itens": [
            {"descricao": "A", "quantidade": 2.0, "unidade": "UN"},
            {"descricao": "B", "quantidade": 0.5, "unidade": "KG"},
            {"descricao": "C", "quantidade": 1.0, "unidade": "UN"},
        ],
    }
    previsto = nota_para_tokens(
        {
            "data": "2026-01-21",
            "itens": [
                {"descricao": "A", "quantidade": 3.0, "unidade": "UN"},
                {"descricao": "B", "quantidade": 0.5, "unidade": "G"},
                {"descricao": "X", "quantidade": 1.0, "unidade": "UN"},
            ],
        }
    )

    metricas = avaliar([previsto], [esperado])

    assert metricas.itens_lidos == pytest.approx(2 / 3)
    assert metricas.quantidade_correta == 0.5
    assert metricas.unidade_correta == 0.5
    assert metricas.notas_corretas == 0.0


def test_nota_toda_correta_exige_itens_quantidade_unidade_e_data():
    certa = _nota("A", "B")
    com_data_errada = _nota("A", "B", data="2026-02-01")
    com_quantidade_errada = {**certa, "itens": [_item("A", 2.0), _item("B")]}

    metricas = avaliar(
        [nota_para_tokens(n) for n in (certa, com_data_errada, com_quantidade_errada)],
        [certa, certa, certa],
    )

    assert metricas.notas_corretas == pytest.approx(1 / 3)


def test_foto_so_de_itens_nao_tem_data_esperada_e_a_data_sai_da_conta():
    so_itens = {"itens": [_item("A"), _item("B")]}
    com_data = _nota("C")

    metricas = avaliar(
        [nota_para_tokens(_nota("A", "B")), nota_para_tokens(com_data)],
        [so_itens, com_data],
    )

    assert metricas.data_correta == 1.0
    assert metricas.notas_corretas == 1.0
