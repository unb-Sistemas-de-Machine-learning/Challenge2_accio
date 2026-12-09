import numpy as np
import pytest
from PIL import Image

from gerador.catalogo import carregar_catalogo
from gerador.conteudo import gerar_nota
from gerador.cupom import Layout, compor_cupom
from gerador.degradacao import (
    ALTURA_MINIMA_DA_FOTO,
    LARGURA_DA_FOTO,
    _borrar_regioes,
    _desbotar_tinta,
    degradar,
)
from gerador.desenho import desenhar_cupom

LADO_DO_CANTO = 20
LIMITE_DE_FUNDO_ESCURO = 110


@pytest.fixture(scope="module")
def catalogo():
    return carregar_catalogo()


def _foto(catalogo, semente: int, layout: Layout = Layout.A):
    nota = gerar_nota(semente, catalogo)
    desenhado = desenhar_cupom(compor_cupom(nota, layout, semente), semente)
    return degradar(desenhado, semente)


def test_foto_tem_largura_fixa_e_altura_minima(catalogo):
    for semente in range(6):
        foto = _foto(catalogo, semente, list(Layout)[semente % 3])

        assert foto.mode == "RGB"
        assert foto.width == LARGURA_DA_FOTO
        assert foto.height >= ALTURA_MINIMA_DA_FOTO


def test_mesma_semente_gera_a_mesma_foto(catalogo):
    assert _foto(catalogo, 4).tobytes() == _foto(catalogo, 4).tobytes()


def test_sementes_diferentes_geram_fotos_diferentes(catalogo):
    assert _foto(catalogo, 1).tobytes() != _foto(catalogo, 2).tobytes()


def test_cantos_mostram_o_fundo_escuro(catalogo):
    foto = np.asarray(_foto(catalogo, 3).convert("L"))
    cantos = [
        foto[:LADO_DO_CANTO, :LADO_DO_CANTO],
        foto[:LADO_DO_CANTO, -LADO_DO_CANTO:],
        foto[-LADO_DO_CANTO:, :LADO_DO_CANTO],
        foto[-LADO_DO_CANTO:, -LADO_DO_CANTO:],
    ]

    assert all(canto.mean() < LIMITE_DE_FUNDO_ESCURO for canto in cantos)


def test_centro_da_foto_e_papel_claro(catalogo):
    foto = np.asarray(_foto(catalogo, 3).convert("L"))
    altura, largura = foto.shape
    miolo = foto[altura // 3 : 2 * altura // 3, largura // 3 : 2 * largura // 3]

    assert np.median(miolo) > LIMITE_DE_FUNDO_ESCURO


def test_tinta_desbotada_fica_mais_clara_que_a_original(catalogo):
    desenhado = desenhar_cupom(compor_cupom(gerar_nota(2, catalogo), Layout.A, 2), 2)
    original = 1 - np.asarray(desenhado.imagem, dtype=np.float32) / 255

    desbotada = _desbotar_tinta(np.random.default_rng(2), desenhado.imagem)

    assert desbotada.max() <= original.max()
    assert desbotada.sum() < original.sum()


def test_borrao_remove_o_contraste_da_regiao(catalogo):
    desenhado = desenhar_cupom(compor_cupom(gerar_nota(5, catalogo), Layout.C, 5), 5)
    assert desenhado.regioes_sensiveis
    x0, y0, x1, y1 = desenhado.regioes_sensiveis[0]

    borrada = _borrar_regioes(desenhado.imagem, desenhado.regioes_sensiveis)

    antes = np.asarray(desenhado.imagem.crop((x0, y0, x1, y1)), np.float32)
    depois = np.asarray(borrada.crop((x0, y0, x1, y1)), np.float32)
    assert depois.std() < antes.std() / 2


def test_borrao_nao_altera_o_resto_da_imagem(catalogo):
    desenhado = desenhar_cupom(compor_cupom(gerar_nota(5, catalogo), Layout.C, 5), 5)
    borrada = _borrar_regioes(desenhado.imagem, desenhado.regioes_sensiveis)

    topo = (0, 0, desenhado.imagem.width, 40)
    assert borrada.crop(topo).tobytes() == desenhado.imagem.crop(topo).tobytes()


def test_cupom_sem_regiao_sensivel_passa_sem_alteracao():
    imagem = Image.new("L", (50, 50), 200)

    assert _borrar_regioes(imagem, ()).tobytes() == imagem.tobytes()
