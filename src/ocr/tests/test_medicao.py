import json

import pytest

from medicao.relatorio import etiquetas_do_manifesto, faixa_de_itens, medir, resumir
from treino.dados import Amostra
from treino.formato import nota_para_tokens


def _nota(*descricoes: str) -> dict:
    return {
        "data": "2026-01-21",
        "itens": [
            {"descricao": d, "quantidade": 1.0, "unidade": "UN"} for d in descricoes
        ],
    }


@pytest.mark.parametrize(
    ("itens", "faixa"),
    [(1, "1 a 5"), (5, "1 a 5"), (6, "6 a 10"), (15, "11 a 15"), (16, "16 ou mais")],
)
def test_faixas_de_tamanho_da_nota(itens, faixa):
    assert faixa_de_itens(itens) == faixa


def test_relatorio_separa_o_geral_dos_grupos():
    esperados = [_nota("A", "B"), _nota("C"), _nota("D")]
    textos = [nota_para_tokens(esperados[0]), "lixo", nota_para_tokens(esperados[2])]

    relatorio = medir(textos, esperados, {"layout": ["A", "B", "A"]})

    assert relatorio["geral"]["notas"] == 3
    assert relatorio["geral"]["json_valido"] == pytest.approx(2 / 3)
    assert relatorio["grupos"]["layout"]["A"]["notas_corretas"] == 1.0
    assert relatorio["grupos"]["layout"]["B"]["json_valido"] == 0.0
    assert "layout" in resumir(relatorio) and "geral" in resumir(relatorio)


def test_etiquetas_com_tamanho_errado_sao_recusadas():
    with pytest.raises(ValueError):
        medir(["x"], [_nota("A")], {"layout": ["A", "B"]})


def test_etiquetas_vem_do_manifesto_na_ordem_das_amostras(tmp_path):
    manifesto = [
        {"id": "nota_2", "itens": 12, "perfil": "forte", "layout": "B"},
        {"id": "nota_1", "itens": 3, "perfil": "leve", "layout": "A"},
    ]
    (tmp_path / "manifesto.jsonl").write_text(
        "\n".join(json.dumps(m) for m in manifesto), encoding="utf-8"
    )
    amostras = [
        Amostra(tmp_path / "imagens" / "nota_1.jpg", {}),
        Amostra(tmp_path / "imagens" / "nota_2.jpg", {}),
    ]

    etiquetas = etiquetas_do_manifesto(tmp_path, amostras)

    assert etiquetas == {
        "itens": ["1 a 5", "11 a 15"],
        "perfil": ["leve", "forte"],
        "layout": ["A", "B"],
    }
