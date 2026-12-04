import json

import pytest
from PIL import Image

from conjunto_real.__main__ import main
from conjunto_real.conjunto import (
    VARIAVEL_DA_PASTA,
    ErroDeConfiguracao,
    carregar_conjunto_real,
    pasta_das_notas_reais,
    validar_pasta,
)

CHAVE = "35261112345678000190650010000123410001234512"


def _anotacao(**mudancas) -> dict:
    base = {
        "data": "2026-11-20",
        "itens": [
            {"descricao": "LEITE INT 1L", "quantidade": 2, "unidade": "UN"},
            {"descricao": "BANANA PRATA kg", "quantidade": 0.512, "unidade": "KG"},
        ],
        "chave_acesso": CHAVE,
        "anotado_por": "Ana",
        "conferido_por": "Bruno",
        "dados_pessoais_borrados": True,
    }
    return {**base, **mudancas}


def _criar(pasta, nome="nota_01", anotacao=None, imagem=True, com_json=True):
    if imagem:
        Image.new("RGB", (40, 60), "white").save(pasta / f"{nome}.jpg")
    if com_json:
        (pasta / f"{nome}.json").write_text(
            json.dumps(anotacao or _anotacao()), encoding="utf-8"
        )


def _mensagens(pasta) -> list[str]:
    return [p.mensagem for p in validar_pasta(pasta).problemas]


def test_nota_correta_vira_amostra_no_formato_do_treino(tmp_path):
    _criar(tmp_path)

    resultado = validar_pasta(tmp_path)

    assert resultado.valido
    assert resultado.itens == 2
    amostra = resultado.amostras[0]
    assert amostra.imagem == tmp_path / "nota_01.jpg"
    assert amostra.rotulo == {
        "data": "2026-11-20",
        "itens": [
            {"descricao": "LEITE INT 1L", "quantidade": 2.0, "unidade": "UN"},
            {"descricao": "BANANA PRATA kg", "quantidade": 0.512, "unidade": "KG"},
        ],
        "chave_acesso": CHAVE,
    }


def test_chave_com_espacos_e_normalizada_e_chave_nula_some_do_rotulo(tmp_path):
    _criar(tmp_path, "a", _anotacao(chave_acesso=" ".join([CHAVE[:4], CHAVE[4:]])))
    _criar(tmp_path, "b", _anotacao(chave_acesso=None))

    rotulos = {a.imagem.stem: a.rotulo for a in validar_pasta(tmp_path).amostras}

    assert rotulos["a"]["chave_acesso"] == CHAVE
    assert "chave_acesso" not in rotulos["b"]


@pytest.mark.parametrize(
    "mudanca,trecho",
    [
        ({"itens": [{"descricao": "X", "quantidade": 1, "unidade": "LT"}]}, "unidade"),
        (
            {"itens": [{"descricao": "X", "quantidade": 0, "unidade": "UN"}]},
            "quantidade",
        ),
        ({"itens": []}, "itens"),
        ({"data": "20/11/2026"}, "data"),
        ({"chave_acesso": CHAVE[:-1]}, "chave_acesso"),
        ({"dados_pessoais_borrados": False}, "dados_pessoais_borrados"),
        ({"preco_total": 10}, "preco_total"),
    ],
)
def test_anotacao_fora_do_esquema_e_recusada(tmp_path, mudanca, trecho):
    _criar(tmp_path, anotacao=_anotacao(**mudanca))

    mensagens = _mensagens(tmp_path)

    assert len(mensagens) == 1 and trecho in mensagens[0]


def test_sem_campos_de_controle_a_nota_e_recusada(tmp_path):
    sem_controle = {
        k: v
        for k, v in _anotacao().items()
        if k not in ("conferido_por", "dados_pessoais_borrados")
    }
    _criar(tmp_path, anotacao=sem_controle)

    mensagens = _mensagens(tmp_path)

    assert "conferido_por" in mensagens[0] and "dados_pessoais_borrados" in mensagens[0]


@pytest.mark.parametrize("conferente", ["Ana", " ana "])
def test_quem_confere_nao_pode_ser_quem_anotou(tmp_path, conferente):
    _criar(tmp_path, anotacao=_anotacao(conferido_por=conferente))

    assert "outra pessoa" in _mensagens(tmp_path)[0]


def test_foto_sem_json_e_json_sem_foto(tmp_path):
    _criar(tmp_path, "so_foto", com_json=False)
    _criar(tmp_path, "so_json", imagem=False)

    problemas = {p.arquivo: p.mensagem for p in validar_pasta(tmp_path).problemas}

    assert "falta o JSON" in problemas["so_foto.jpg"]
    assert "não há foto" in problemas["so_json.json"]


def test_arquivo_que_nao_e_imagem_e_json_quebrado(tmp_path):
    (tmp_path / "a.jpg").write_bytes(b"isto nao e uma imagem")
    (tmp_path / "a.json").write_text(json.dumps(_anotacao()), encoding="utf-8")
    _criar(tmp_path, "b", imagem=True, com_json=False)
    (tmp_path / "b.json").write_text("{quebrado", encoding="utf-8")

    problemas = {p.arquivo: p.mensagem for p in validar_pasta(tmp_path).problemas}

    assert "não é uma imagem" in problemas["a.json"]
    assert "JSON ilegível" in problemas["b.json"]


def test_foto_com_gps_nos_metadados_e_recusada(tmp_path):
    exif = Image.Exif()
    exif.get_ifd(0x8825).update({1: "S", 2: (15.0, 47.0, 0.0)})
    Image.new("RGB", (40, 60), "white").save(tmp_path / "nota_01.jpg", exif=exif)
    (tmp_path / "nota_01.json").write_text(json.dumps(_anotacao()), encoding="utf-8")

    assert "GPS" in _mensagens(tmp_path)[0]


def test_mesma_chave_em_duas_notas_e_recusada(tmp_path):
    _criar(tmp_path, "a")
    _criar(tmp_path, "b")

    assert any("mesma chave" in m for m in _mensagens(tmp_path))


def test_nota_com_problema_fica_fora_das_amostras(tmp_path):
    _criar(tmp_path, "boa", _anotacao(chave_acesso=None))
    _criar(tmp_path, "ruim", _anotacao(data="ontem"))

    resultado = validar_pasta(tmp_path)

    assert [a.imagem.stem for a in resultado.amostras] == ["boa"]
    with pytest.raises(ErroDeConfiguracao):
        carregar_conjunto_real(tmp_path)


def test_a_pasta_vem_do_ambiente_e_nao_pode_estar_num_repositorio(
    tmp_path, monkeypatch
):
    monkeypatch.delenv(VARIAVEL_DA_PASTA, raising=False)
    with pytest.raises(ErroDeConfiguracao, match=VARIAVEL_DA_PASTA):
        pasta_das_notas_reais()

    monkeypatch.setenv(VARIAVEL_DA_PASTA, str(tmp_path))
    assert pasta_das_notas_reais() == tmp_path.resolve()

    (tmp_path / ".git").mkdir()
    with pytest.raises(ErroDeConfiguracao, match="repositório Git"):
        pasta_das_notas_reais()

    with pytest.raises(ErroDeConfiguracao, match="não existe"):
        pasta_das_notas_reais(str(tmp_path / "nao_existe"))


def test_comando_devolve_o_codigo_de_saida_e_nao_imprime_o_conteudo(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setenv(VARIAVEL_DA_PASTA, str(tmp_path))
    _criar(tmp_path, "boa", _anotacao(chave_acesso=None))
    assert main(["validar"]) == 0
    assert "1 nota(s) válida(s), 2 itens, 0 problema(s)" in capsys.readouterr().out

    _criar(tmp_path, "ruim", _anotacao(data="ontem"))
    assert main(["validar"]) == 1
    saida = capsys.readouterr().out
    assert "ruim.json: data" in saida and "LEITE" not in saida

    monkeypatch.delenv(VARIAVEL_DA_PASTA)
    assert main(["validar"]) == 2


def test_foto_so_de_itens_pode_ficar_sem_data_e_vira_rotulo_sem_data(tmp_path):
    sem_data = _anotacao(enquadramento="so_itens", chave_acesso=None)
    del sem_data["data"]
    _criar(tmp_path, "recorte", sem_data)
    _criar(tmp_path, "inteira", _anotacao(chave_acesso=None))

    resultado = carregar_conjunto_real(tmp_path)

    rotulos = {a.imagem.stem: a.rotulo for a in resultado.amostras}
    assert "data" not in rotulos["recorte"]
    assert rotulos["inteira"]["data"] == "2026-11-20"
    assert dict(zip(rotulos, resultado.enquadramentos)) == {
        "inteira": "inteira",
        "recorte": "so_itens",
    }


def test_nota_inteira_sem_data_e_recusada(tmp_path):
    sem_data = _anotacao()
    del sem_data["data"]
    _criar(tmp_path, anotacao=sem_data)

    assert "data é obrigatória" in _mensagens(tmp_path)[0]
