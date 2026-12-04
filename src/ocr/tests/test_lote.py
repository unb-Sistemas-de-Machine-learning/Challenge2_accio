import hashlib
import json
from pathlib import Path

import pytest

from gerador.cupom import Layout
from gerador.esquema import Nota
from gerador.lote import (
    ARQUIVO_DE_MANIFESTO,
    ARQUIVO_DE_METADADOS,
    gerar_lote,
    main,
)

QUANTIDADE = 6
SEMENTE_INICIAL = 10
CAMPOS_PROIBIDOS = {"preco_unitario", "preco_total", "total", "mercado", "cnpj"}


def _linhas(arquivo: Path) -> list[dict]:
    return [json.loads(linha) for linha in arquivo.read_text().splitlines()]


@pytest.fixture(scope="module")
def lote(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("lote")
    registros = gerar_lote(pasta, QUANTIDADE, SEMENTE_INICIAL)
    return pasta, registros


def test_gera_uma_imagem_e_uma_linha_de_metadados_por_nota(lote):
    pasta, registros = lote

    assert len(registros) == QUANTIDADE
    assert len(_linhas(pasta / ARQUIVO_DE_METADADOS)) == QUANTIDADE
    for registro in registros:
        assert (pasta / registro.arquivo).is_file()


def test_ids_seguem_as_sementes_consecutivas(lote):
    _, registros = lote

    esperados = [f"nota_{s:07d}" for s in range(SEMENTE_INICIAL, SEMENTE_INICIAL + 6)]
    assert [r.id for r in registros] == esperados


def test_metadados_seguem_o_formato_do_donut(lote):
    pasta, _ = lote

    for linha in _linhas(pasta / ARQUIVO_DE_METADADOS):
        assert set(linha) == {"file_name", "ground_truth"}
        assert (pasta / linha["file_name"]).is_file()
        rotulo = json.loads(linha["ground_truth"])
        assert set(rotulo) == {"gt_parse"}
        Nota.model_validate(rotulo["gt_parse"])


def test_rotulo_nao_tem_preco_nem_dados_do_mercado(lote):
    pasta, _ = lote

    for linha in _linhas(pasta / ARQUIVO_DE_METADADOS):
        texto = linha["ground_truth"]
        assert all(f'"{campo}"' not in texto for campo in CAMPOS_PROIBIDOS)


def test_manifesto_traz_hash_layout_e_tamanho_da_imagem(lote):
    pasta, registros = lote
    manifesto = _linhas(pasta / ARQUIVO_DE_MANIFESTO)

    assert [m["id"] for m in manifesto] == [r.id for r in registros]
    for item in manifesto:
        conteudo = (pasta / item["arquivo"]).read_bytes()
        assert item["sha256"] == hashlib.sha256(conteudo).hexdigest()
        assert item["layout"] in {layout.value for layout in Layout}
        assert item["largura"] == 900
        assert item["altura"] >= 1600
        assert item["itens"] >= 3


def test_mesmas_sementes_geram_o_mesmo_lote(lote, tmp_path):
    pasta, _ = lote

    gerar_lote(tmp_path, QUANTIDADE, SEMENTE_INICIAL)

    for nome in (ARQUIVO_DE_METADADOS, ARQUIVO_DE_MANIFESTO):
        assert (tmp_path / nome).read_bytes() == (pasta / nome).read_bytes()


def test_varios_processos_geram_o_mesmo_lote(lote, tmp_path):
    pasta, _ = lote

    gerar_lote(tmp_path, QUANTIDADE, SEMENTE_INICIAL, processos=2)

    for nome in (ARQUIVO_DE_METADADOS, ARQUIVO_DE_MANIFESTO):
        assert (tmp_path / nome).read_bytes() == (pasta / nome).read_bytes()


def test_recusa_pasta_que_ja_tem_um_lote(lote):
    pasta, _ = lote

    with pytest.raises(FileExistsError):
        gerar_lote(pasta, 1)


def test_linha_de_comando_gera_o_lote(tmp_path, capsys):
    saida = tmp_path / "cli"

    main(["--saida", str(saida), "--quantidade", "2", "--processos", "1"])

    assert len(_linhas(saida / ARQUIVO_DE_METADADOS)) == 2
    assert "2 notas geradas" in capsys.readouterr().out
