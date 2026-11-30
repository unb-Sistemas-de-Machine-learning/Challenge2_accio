import re
from collections import Counter

import pytest

from gerador.catalogo import carregar_catalogo

CATEGORIAS_DE_ALIMENTO = {
    "laticinios_frios",
    "carnes_peixes",
    "ovos",
    "hortifruti",
    "padaria_doces",
    "mercearia",
    "bebidas",
    "congelados",
}
PADRAO_DESCRICAO_IMPRESSA = re.compile(r"^[A-Z0-9 ./,%-]+$")
QUILO_MINUSCULO = re.compile(r"(?<=\d)kg\b|\bkg\b")
TAMANHO_MAXIMO_DESCRICAO = 48
MINIMO_DE_PRODUTOS = 300


@pytest.fixture(scope="module")
def descricoes():
    return {p.descricao_impressa for p in carregar_catalogo()}


@pytest.fixture(scope="module")
def catalogo():
    return carregar_catalogo()


def test_catalogo_tem_produtos_suficientes(catalogo):
    assert len(catalogo) >= MINIMO_DE_PRODUTOS


def test_descricoes_impressas_sao_unicas(catalogo):
    repetidas = [
        d for d, n in Counter(p.descricao_impressa for p in catalogo).items() if n > 1
    ]

    assert repetidas == []


def test_descricoes_seguem_o_estilo_de_cupom(catalogo):
    invalidas = [
        p.descricao_impressa
        for p in catalogo
        if not PADRAO_DESCRICAO_IMPRESSA.match(
            QUILO_MINUSCULO.sub("KG", p.descricao_impressa)
        )
        or len(p.descricao_impressa) > TAMANHO_MAXIMO_DESCRICAO
    ]

    assert invalidas == []


def test_nenhuma_descricao_repete_palavra_em_sequencia(catalogo):
    repetidas = [
        p.descricao_impressa
        for p in catalogo
        if any(
            a == b
            for a, b in zip(
                p.descricao_impressa.split(), p.descricao_impressa.split()[1:]
            )
        )
    ]

    assert repetidas == []


def test_todas_as_categorias_sao_de_alimento(catalogo):
    assert {p.categoria for p in catalogo} <= CATEGORIAS_DE_ALIMENTO


def test_faixa_de_preco_e_coerente(catalogo):
    incoerentes = [
        p.descricao_impressa for p in catalogo if not 0 < p.preco_min <= p.preco_max
    ]

    assert incoerentes == []


def test_produto_expande_marca_e_tamanho(descricoes):
    assert "LEITE INT PARM 1L" in descricoes
    assert "ARROZ TIPO 1 TIO JOAO 5KG" in descricoes


def test_ordem_de_marca_tamanho_e_variante_varia(descricoes):
    assert "REFRI COLA PEPSI 2L ORIG" in descricoes
    assert "REFRI COLA ORIG PEPSI 2L" in descricoes


def test_quilo_minusculo_aparece_nos_tamanhos(descricoes):
    assert "FARINHA TRIGO DONA BENTA 1KG" in descricoes
    assert "FARINHA TRIGO DONA BENTA 1kg" in descricoes


def test_pesaveis_terminam_com_quilo_em_maiusculo_ou_minusculo(descricoes):
    assert {"MAMINHA", "MAMINHA KG", "MAMINHA kg"} <= descricoes


def test_produtos_pesados_usam_quilo(catalogo):
    banana = [p for p in catalogo if p.nome_normalizado == "banana prata"]

    assert banana
    assert {p.unidade.value for p in banana} == {"KG"}


def test_itens_embalados_usam_unidade_un(catalogo):
    embalados = {
        p.unidade.value
        for p in catalogo
        if p.nome_normalizado in {"farinha de trigo", "oleo de soja", "salsicha"}
    }

    assert embalados == {"UN"}
