import json
import re

import pytest

from gerador.catalogo import carregar_catalogo
from gerador.conteudo import gerar_nota
from gerador.esquema import Nota
from treino.formato import (
    TOKEN_DE_TAREFA,
    motivo_da_invalidez,
    nota_para_tokens,
    tokens_especiais,
    validar_saida_incompleta,
    validar_saida,
)

CHAVE = "5325" * 11


def _rotulo(itens: list[dict], **extras) -> dict:
    return {"data": "2026-01-21", "itens": itens, **extras}


def _item(descricao="LEITE INT PARM 1L", quantidade=1.0, unidade="UN") -> dict:
    return {"descricao": descricao, "quantidade": quantidade, "unidade": unidade}


def test_nota_vira_sequencia_de_tokens_com_separador_entre_itens():
    rotulo = _rotulo([_item(), _item("BANANA PRATA", 0.512, "KG")], chave_acesso=CHAVE)

    assert nota_para_tokens(rotulo) == (
        "<s_data>2026-01-21</s_data><s_itens>"
        "<s_descricao>LEITE INT PARM 1L</s_descricao>"
        "<s_quantidade>1</s_quantidade><s_unidade>UN</s_unidade><sep/>"
        "<s_descricao>BANANA PRATA</s_descricao>"
        "<s_quantidade>0.512</s_quantidade><s_unidade>KG</s_unidade>"
        f"</s_itens><s_chave_acesso>{CHAVE}</s_chave_acesso>"
    )


def test_ida_e_volta_preserva_a_nota_com_um_unico_item():
    rotulo = _rotulo([_item(quantidade=3.0)], chave_acesso=CHAVE)

    volta = validar_saida(nota_para_tokens(rotulo))

    assert volta == Nota.model_validate(rotulo)
    assert len(volta.itens) == 1


def test_ida_e_volta_preserva_notas_geradas():
    catalogo = carregar_catalogo()
    for semente in range(100):
        rotulo = json.loads(gerar_nota(semente, catalogo).rotulo().model_dump_json())

        volta = validar_saida(nota_para_tokens(rotulo))

        assert volta == Nota.model_validate(rotulo), semente


def test_chave_de_acesso_e_opcional():
    volta = validar_saida(nota_para_tokens(_rotulo([_item()])))

    assert volta is not None
    assert volta.chave_acesso is None


TEXTOS_QUEBRADOS = [
    "",
    "texto solto",
    "<s_data>2026-01-21</s_data>",
    "<s_data>2026-01-21</s_data><s_itens></s_itens>",
    "<s_data>2026-01-21</s_data><s_itens><s_descricao>X</s_descricao></s_itens>",
    (
        "<s_data>2026-01-21</s_data><s_itens><s_descricao>X</s_descricao>"
        "<s_quantidade>1</s_quantidade><s_unidade>UN</s_unidade>"
    ),
]


@pytest.mark.parametrize("texto", TEXTOS_QUEBRADOS)
def test_saida_quebrada_nao_vira_nota(texto):
    assert validar_saida(texto) is None


@pytest.mark.parametrize(
    ("campos", "descricao", "quantidade"),
    [
        (
            "<s_quantidade>2</s_quantidade><s_unidade>UN</s_unidade>",
            None,
            2,
        ),
        (
            "<s_descricao>LEITE</s_descricao><s_unidade>UN</s_unidade>",
            "LEITE",
            None,
        ),
    ],
)
def test_saida_com_nome_ou_quantidade_ausente_pode_ser_completada(
    campos, descricao, quantidade
):
    texto = f"<s_data>2026-01-21</s_data><s_itens>{campos}</s_itens>"

    assert validar_saida(texto) is None
    nota = validar_saida_incompleta(texto)

    assert nota is not None
    assert nota.itens[0].descricao == descricao
    assert nota.itens[0].quantidade == quantidade


@pytest.mark.parametrize(
    ("trecho_bom", "trecho_ruim"),
    [
        ("<s_quantidade>1</s_quantidade>", "<s_quantidade>muito</s_quantidade>"),
        ("<s_unidade>UN</s_unidade>", "<s_unidade>LATA</s_unidade>"),
        ("<s_data>2026-01-21</s_data>", "<s_data>ontem</s_data>"),
    ],
)
def test_saida_fora_do_esquema_e_invalida(trecho_bom, trecho_ruim):
    texto = nota_para_tokens(_rotulo([_item()]))

    assert trecho_bom in texto
    assert validar_saida(texto.replace(trecho_bom, trecho_ruim)) is None


def test_tokens_especiais_cobrem_todas_as_tags_usadas():
    tokens = set(tokens_especiais())
    texto = nota_para_tokens(_rotulo([_item(), _item()], chave_acesso=CHAVE))

    assert set(re.findall(r"</?s_\w+>|<sep/>", texto)) <= tokens
    assert TOKEN_DE_TAREFA in tokens


def test_virgula_decimal_so_e_aceita_no_modo_tolerante():
    texto = nota_para_tokens(_rotulo([_item(quantidade=2.0)])).replace(
        "<s_quantidade>2</s_quantidade>", "<s_quantidade>2,000</s_quantidade>"
    )

    assert validar_saida(texto, tolerante=False) is None
    assert validar_saida(texto).itens[0].quantidade == 2.0


@pytest.mark.parametrize("chave", [CHAVE[:-1], CHAVE + "7", "abc"])
def test_chave_ilegivel_e_descartada_sem_perder_os_itens_no_modo_tolerante(chave):
    texto = nota_para_tokens(_rotulo([_item(), _item("BANANA PRATA", 0.5, "KG")]))
    texto += f"<s_chave_acesso>{chave}</s_chave_acesso>"

    assert validar_saida(texto, tolerante=False) is None
    nota = validar_saida(texto)
    assert nota is not None
    assert nota.chave_acesso is None
    assert [i.descricao for i in nota.itens] == ["LEITE INT PARM 1L", "BANANA PRATA"]


def test_tolerancia_nao_aceita_o_que_esta_fora_do_esquema():
    texto = nota_para_tokens(_rotulo([_item(unidade="LATA")]))

    assert validar_saida(texto) is None


@pytest.mark.parametrize(
    ("impresso", "esperado"), [("Kg", "KG"), ("kg", "KG"), ("Un", "UN")]
)
def test_unidade_impressa_em_outra_caixa_e_aceita_no_modo_tolerante(impresso, esperado):
    texto = nota_para_tokens(_rotulo([_item(unidade=esperado)])).replace(
        f"<s_unidade>{esperado}</s_unidade>", f"<s_unidade>{impresso}</s_unidade>"
    )

    assert validar_saida(texto, tolerante=False) is None
    assert validar_saida(texto).itens[0].unidade.value == esperado


def test_motivo_e_nulo_quando_a_saida_e_valida():
    assert motivo_da_invalidez(nota_para_tokens(_rotulo([_item()]))) is None


def test_motivo_aponta_estrutura_incompleta():
    assert "estrutura" in motivo_da_invalidez("<s_data>2026-01-21</s_data>")


@pytest.mark.parametrize(
    ("trecho_bom", "trecho_ruim", "campo"),
    [
        ("<s_unidade>UN</s_unidade>", "<s_unidade>LATA</s_unidade>", "unidade"),
        ("<s_data>2026-01-21</s_data>", "<s_data>2026-13-45</s_data>", "data"),
        (
            "<s_quantidade>1</s_quantidade>",
            "<s_quantidade>x</s_quantidade>",
            "quantidade",
        ),
    ],
)
def test_motivo_cita_o_campo_que_falhou(trecho_bom, trecho_ruim, campo):
    texto = nota_para_tokens(_rotulo([_item()])).replace(trecho_bom, trecho_ruim)

    assert campo in motivo_da_invalidez(texto)
