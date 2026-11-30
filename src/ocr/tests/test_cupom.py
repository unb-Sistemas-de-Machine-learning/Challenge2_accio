import re
from decimal import Decimal

import pytest

from gerador.catalogo import carregar_catalogo
from gerador.conteudo import gerar_nota
from gerador.cupom import Cupom, Layout, Linha, Qr, compor_cupom, formatar_numero

SEMENTES = range(60)


@pytest.fixture(scope="module")
def catalogo():
    return carregar_catalogo()


def _linhas(cupom: Cupom) -> list[Linha]:
    linhas = []
    for elemento in cupom.elementos:
        if isinstance(elemento, Qr):
            linhas.extend(elemento.ao_lado)
        else:
            linhas.append(elemento)
    return linhas


def _texto(cupom: Cupom) -> str:
    return "\n".join(linha.texto for linha in _linhas(cupom))


def _cupons(catalogo):
    for semente in SEMENTES:
        nota = gerar_nota(semente, catalogo)
        for layout in Layout:
            yield nota, compor_cupom(nota, layout, semente)


def test_formata_numero_no_padrao_brasileiro():
    assert formatar_numero(Decimal("1234.5"), 2) == "1.234,50"
    assert formatar_numero(Decimal("0.512"), 3) == "0,512"
    assert formatar_numero(Decimal(2), 0) == "2"


def test_mesma_semente_gera_o_mesmo_cupom(catalogo):
    nota = gerar_nota(5, catalogo)

    assert compor_cupom(nota, Layout.A, 5) == compor_cupom(nota, Layout.A, 5)


def test_nenhuma_linha_passa_da_largura_do_papel(catalogo):
    estouradas = []
    for _, cupom in _cupons(catalogo):
        for elemento in cupom.elementos:
            if isinstance(elemento, Qr):
                largura = cupom.colunas * (1 - elemento.fracao_da_largura)
                linhas = elemento.ao_lado
            else:
                largura, linhas = cupom.colunas, [elemento]
            estouradas += [
                (cupom.layout, linha.texto)
                for linha in linhas
                if len(linha.texto) * linha.escala > largura
            ]

    assert estouradas == []


def test_todas_as_descricoes_aparecem_no_cupom(catalogo):
    for nota, cupom in _cupons(catalogo):
        texto_sem_espacos = re.sub(r"\s", "", _texto(cupom))
        for item in nota.itens:
            descricao = re.sub(r"\s", "", item.produto.descricao_impressa)
            assert descricao in texto_sem_espacos, (cupom.layout, descricao)


def test_total_e_chave_agrupada_aparecem_no_cupom(catalogo):
    for nota, cupom in _cupons(catalogo):
        texto = _texto(cupom)
        chave_agrupada = " ".join(re.findall(r"\d{4}", nota.chave_acesso))

        assert formatar_numero(nota.total, 2) in texto
        assert chave_agrupada in texto


def test_cpf_aparece_marcado_como_sensivel(catalogo):
    for _, cupom in _cupons(catalogo):
        sensiveis = [linha for linha in _linhas(cupom) if linha.sensivel]

        assert sensiveis, cupom.layout
        assert all("CPF" in l.texto or "Consumidor" in l.texto for l in sensiveis)


def test_layout_c_nao_tem_separador_e_os_outros_tem(catalogo):
    nota = gerar_nota(1, catalogo)

    def tem_separador(layout):
        return "-" * 20 in _texto(compor_cupom(nota, layout, 1))

    assert tem_separador(Layout.A)
    assert tem_separador(Layout.B)
    assert not tem_separador(Layout.C)


def test_layout_c_cola_unidade_na_quantidade_dos_pesaveis(catalogo):
    textos = [
        _texto(compor_cupom(gerar_nota(s, catalogo), Layout.C, s)) for s in SEMENTES
    ]

    assert any(re.search(r"\d,\d{3}Kg", texto) for texto in textos)


def test_layout_a_mostra_tres_casas_ate_nos_unitarios(catalogo):
    texto = _texto(compor_cupom(gerar_nota(2, catalogo), Layout.A, 2))

    assert re.search(r"\d,000 UN x", texto)


def test_qr_code_tem_a_chave_de_acesso(catalogo):
    nota = gerar_nota(4, catalogo)
    cupom = compor_cupom(nota, Layout.C, 4)
    qr = next(e for e in cupom.elementos if isinstance(e, Qr))

    assert nota.chave_acesso in qr.conteudo
