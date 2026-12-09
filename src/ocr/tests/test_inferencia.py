import io

import pytest

pytest.importorskip("torch")

from PIL import Image

from inferencia import leitor as modulo
from inferencia.leitor import ImagemInvalida, LeitorDeNotas

TEXTO_VALIDO = (
    "<s_data>2026-11-20</s_data><s_itens>"
    "<s_descricao>LEITE INT 1L</s_descricao><s_quantidade>2</s_quantidade>"
    "<s_unidade>UN</s_unidade></s_itens>"
)
TEXTO_SEM_NOME = (
    "<s_data>2026-11-20</s_data><s_itens>"
    "<s_quantidade>2</s_quantidade><s_unidade>UN</s_unidade></s_itens>"
)


def _png() -> bytes:
    saida = io.BytesIO()
    Image.new("RGB", (40, 60), "white").save(saida, format="PNG")
    return saida.getvalue()


@pytest.fixture
def leitor(monkeypatch):
    monkeypatch.setattr(modulo, "preparar_imagem", lambda donut, imagem: _Tensor())
    return LeitorDeNotas(donut=object())


class _Tensor:
    def unsqueeze(self, _):
        return self


def test_le_a_nota_e_mede_o_tempo(leitor, monkeypatch):
    monkeypatch.setattr(modulo, "gerar_de_pixels", lambda donut, pixels: [TEXTO_VALIDO])

    leitura = leitor.ler(_png())

    assert leitura.nota is not None
    assert leitura.nota.itens[0].descricao == "LEITE INT 1L"
    assert leitura.motivo_da_invalidez is None
    assert leitura.segundos >= 0


def test_saida_invalida_devolve_o_motivo_e_o_texto_bruto(leitor, monkeypatch):
    monkeypatch.setattr(modulo, "gerar_de_pixels", lambda donut, pixels: ["lixo"])

    leitura = leitor.ler(_png())

    assert leitura.nota is None
    assert leitura.texto == "lixo"
    assert leitura.motivo_da_invalidez


def test_saida_sem_nome_do_item_pode_ser_completada_na_revisao(leitor, monkeypatch):
    monkeypatch.setattr(
        modulo, "gerar_de_pixels", lambda donut, pixels: [TEXTO_SEM_NOME]
    )

    leitura = leitor.ler(_png())

    assert leitura.nota is not None
    assert leitura.nota.itens[0].descricao is None
    assert leitura.nota.itens[0].quantidade == 2
    assert leitura.motivo_da_invalidez is None


def test_arquivo_que_nao_e_imagem_e_recusado(leitor):
    with pytest.raises(ImagemInvalida):
        leitor.ler(b"isto nao e uma imagem")
