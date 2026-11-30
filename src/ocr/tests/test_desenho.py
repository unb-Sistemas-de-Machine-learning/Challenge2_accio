from dataclasses import replace

import pytest

from gerador.catalogo import carregar_catalogo
from gerador.conteudo import gerar_nota
from gerador.cupom import Layout, Linha, Qr, compor_cupom
from gerador.desenho import FAMILIAS_DE_FONTE, PASTA_DE_FONTES, desenhar_cupom


@pytest.fixture(scope="module")
def catalogo():
    return carregar_catalogo()


def _desenhar(catalogo, semente: int, layout: Layout):
    nota = gerar_nota(semente, catalogo)
    cupom = compor_cupom(nota, layout, semente)
    return cupom, desenhar_cupom(cupom, semente)


def test_fontes_versionadas_existem():
    for regular, negrito in FAMILIAS_DE_FONTE.values():
        assert (PASTA_DE_FONTES / regular).is_file()
        assert (PASTA_DE_FONTES / negrito).is_file()


@pytest.mark.parametrize("layout", list(Layout))
def test_cupom_vira_imagem_em_tons_de_cinza_estreita_e_alta(catalogo, layout):
    _, desenhado = _desenhar(catalogo, 3, layout)

    assert desenhado.imagem.mode == "L"
    assert desenhado.imagem.height > 2 * desenhado.imagem.width


def test_mesma_semente_gera_a_mesma_imagem(catalogo):
    _, primeira = _desenhar(catalogo, 9, Layout.B)
    _, segunda = _desenhar(catalogo, 9, Layout.B)

    assert primeira.imagem.tobytes() == segunda.imagem.tobytes()


def test_cupom_com_mais_itens_fica_mais_alto(catalogo):
    nota = gerar_nota(1, catalogo)
    curta = replace(nota, itens=nota.itens[:3])

    alta = desenhar_cupom(compor_cupom(nota, Layout.C, 1), 1).imagem
    baixa = desenhar_cupom(compor_cupom(curta, Layout.C, 1), 1).imagem

    assert len(nota.itens) > 3
    assert alta.height > baixa.height


@pytest.mark.parametrize("layout", list(Layout))
def test_regioes_sensiveis_ficam_dentro_da_imagem(catalogo, layout):
    cupom, desenhado = _desenhar(catalogo, 5, layout)
    largura, altura = desenhado.imagem.size
    linhas_sensiveis = [
        linha
        for elemento in cupom.elementos
        for linha in (elemento.ao_lado if isinstance(elemento, Qr) else [elemento])
        if isinstance(linha, Linha) and linha.sensivel
    ]

    assert len(desenhado.regioes_sensiveis) == len(linhas_sensiveis)
    for x0, y0, x1, y1 in desenhado.regioes_sensiveis:
        assert 0 <= x0 < x1 <= largura
        assert 0 <= y0 < y1 <= altura


@pytest.mark.parametrize("layout", list(Layout))
def test_texto_nao_passa_da_borda_direita(catalogo, layout):
    _, desenhado = _desenhar(catalogo, 7, layout)
    imagem = desenhado.imagem
    faixa_da_borda = imagem.crop((imagem.width - 2, 0, imagem.width, imagem.height))

    assert faixa_da_borda.getextrema()[0] > 200
