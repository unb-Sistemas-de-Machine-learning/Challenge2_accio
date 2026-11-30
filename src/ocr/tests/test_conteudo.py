import re
from decimal import Decimal

import pytest

from gerador.catalogo import carregar_catalogo
from gerador.conteudo import (
    MAXIMO_DE_ITENS,
    MINIMO_DE_ITENS,
    PASSO_DA_BALANCA,
    gerar_nota,
)
from gerador.esquema import Nota, Unidade

SEMENTES = range(200)
PADRAO_CNPJ = re.compile(r"^\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}$")
CAMPOS_DE_PRECO = {"preco_unitario", "preco_total", "total"}


@pytest.fixture(scope="module")
def catalogo():
    return carregar_catalogo()


def test_mesma_semente_gera_a_mesma_nota(catalogo):
    assert gerar_nota(7, catalogo) == gerar_nota(7, catalogo)


def test_sementes_diferentes_geram_notas_diferentes(catalogo):
    assert gerar_nota(1, catalogo) != gerar_nota(2, catalogo)


def test_quantidade_de_itens_fica_na_faixa(catalogo):
    tamanhos = {len(gerar_nota(s, catalogo).itens) for s in SEMENTES}

    assert min(tamanhos) >= MINIMO_DE_ITENS
    assert max(tamanhos) <= MAXIMO_DE_ITENS
    assert len(tamanhos) > 5


def test_total_e_soma_dos_itens_e_cada_item_confere(catalogo):
    for semente in SEMENTES:
        nota = gerar_nota(semente, catalogo)

        assert nota.total == sum(i.preco_total for i in nota.itens)
        for item in nota.itens:
            esperado = (item.quantidade * item.preco_unitario).quantize(Decimal("0.01"))
            assert item.preco_total == esperado


def test_preco_fica_dentro_da_faixa_do_produto(catalogo):
    for semente in SEMENTES:
        for item in gerar_nota(semente, catalogo).itens:
            assert (
                Decimal(str(item.produto.preco_min)) - Decimal("0.01")
                <= item.preco_unitario
                <= Decimal(str(item.produto.preco_max)) + Decimal("0.01")
            )


def test_pesaveis_saem_em_multiplos_da_balanca_e_embalados_em_inteiros(catalogo):
    for semente in SEMENTES:
        for item in gerar_nota(semente, catalogo).itens:
            if item.produto.unidade is Unidade.KG:
                assert item.quantidade % PASSO_DA_BALANCA == 0
            else:
                assert item.quantidade == item.quantidade.to_integral_value()


def test_pesavel_pode_repetir_em_varias_linhas(catalogo):
    repetidas = 0
    for semente in SEMENTES:
        descricoes = [
            i.produto.descricao_impressa
            for i in gerar_nota(semente, catalogo).itens
            if i.produto.unidade is Unidade.KG
        ]
        repetidas += len(descricoes) - len(set(descricoes))

    assert repetidas > 0


def test_cnpj_do_mercado_esta_formatado(catalogo):
    assert PADRAO_CNPJ.match(gerar_nota(3, catalogo).cnpj)


def test_chave_de_acesso_tem_44_digitos_e_embute_o_cnpj(catalogo):
    for semente in SEMENTES:
        nota = gerar_nota(semente, catalogo)
        cnpj_sem_pontuacao = re.sub(r"\D", "", nota.cnpj)

        assert re.fullmatch(r"\d{44}", nota.chave_acesso)
        assert nota.chave_acesso[6:20] == cnpj_sem_pontuacao
        assert nota.chave_acesso[2:6] == nota.data.strftime("%y%m")


def test_rotulo_e_valido_e_nao_tem_preco(catalogo):
    nota = gerar_nota(11, catalogo)

    rotulo = nota.rotulo()
    campos = set(rotulo.model_dump()) | {
        campo for item in rotulo.model_dump()["itens"] for campo in item
    }

    assert isinstance(rotulo, Nota)
    assert campos.isdisjoint(CAMPOS_DE_PRECO)
    assert len(rotulo.itens) == len(nota.itens)
    assert rotulo.itens[0].descricao == nota.itens[0].produto.descricao_impressa
