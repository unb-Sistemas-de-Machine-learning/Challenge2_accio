import json
from collections import Counter

import pytest

from gerador.catalogo import carregar_catalogo
from gerador.conteudo import gerar_nota
from gerador.cupom import Layout, compor_cupom
from gerador.degradacao import ALTURA_MINIMA_DA_FOTO, LARGURA_DA_FOTO, degradar
from gerador.desenho import desenhar_cupom
from gerador.lote import ARQUIVO_DE_MANIFESTO, gerar_lote
from gerador.perfis import (
    PERFIL_FORTE,
    PERFIL_LEVE,
    PERFIL_PADRAO,
    PERFIS_SORTEAVEIS,
    sortear_perfil,
)


@pytest.fixture(scope="module")
def cupom_longo():
    catalogo = carregar_catalogo()
    semente = next(s for s in range(500) if len(gerar_nota(s, catalogo).itens) >= 25)
    nota = gerar_nota(semente, catalogo)
    return semente, desenhar_cupom(compor_cupom(nota, Layout.A, semente), semente)


def test_perfil_sorteado_e_deterministico():
    assert [sortear_perfil(s) for s in range(50)] == [
        sortear_perfil(s) for s in range(50)
    ]


def test_os_tres_perfis_aparecem_em_proporcao_proxima_da_planejada():
    contagem = Counter(sortear_perfil(s).nome for s in range(2000))

    assert set(contagem) == {p.nome for p in PERFIS_SORTEAVEIS}
    assert 0.22 < contagem["forte"] / 2000 < 0.28
    assert 0.40 < contagem["medio"] / 2000 < 0.50


def test_perfil_padrao_e_o_comportamento_antigo(cupom_longo):
    semente, cupom = cupom_longo

    assert (
        degradar(cupom, semente).tobytes()
        == degradar(cupom, semente, PERFIL_PADRAO).tobytes()
    )


def test_perfil_retrato_mantem_900_por_1600_mesmo_em_nota_longa(cupom_longo):
    semente, cupom = cupom_longo

    foto = degradar(cupom, semente, PERFIL_LEVE)

    assert foto.size == (LARGURA_DA_FOTO, ALTURA_MINIMA_DA_FOTO)
    assert degradar(cupom, semente, PERFIL_PADRAO).height > ALTURA_MINIMA_DA_FOTO


def test_perfil_forte_deixa_a_foto_mais_degradada_que_o_leve(cupom_longo):
    semente, cupom = cupom_longo

    leve = degradar(cupom, semente, PERFIL_LEVE).convert("L")
    forte = degradar(cupom, semente, PERFIL_FORTE).convert("L")

    assert forte.tobytes() != leve.tobytes()
    assert PERFIL_FORTE.desfoque[0] > PERFIL_LEVE.desfoque[1]
    assert PERFIL_FORTE.angulo_maximo_em_graus > PERFIL_LEVE.angulo_maximo_em_graus


def test_lote_com_perfis_registra_o_perfil_no_manifesto(tmp_path):
    gerar_lote(tmp_path, 6, 10, com_perfis=True)

    perfis = [
        json.loads(linha)["perfil"]
        for linha in (tmp_path / ARQUIVO_DE_MANIFESTO).read_text().splitlines()
    ]

    assert perfis == [sortear_perfil(s).nome for s in range(10, 16)]


def test_lote_sem_perfis_usa_o_perfil_padrao(tmp_path):
    registros = gerar_lote(tmp_path, 2, 10)

    assert {r.perfil for r in registros} == {"padrao"}
