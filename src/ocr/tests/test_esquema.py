import pytest
from pydantic import ValidationError

from gerador.esquema import Nota

CHAVE_VALIDA = "35261112345678000190650010000123410001234512"


def nota_valida(**alteracoes) -> dict:
    nota = {
        "mercado": "SUPERMERCADO EXEMPLO LTDA",
        "cnpj": "12.345.678/0001-90",
        "data": "2026-11-20",
        "itens": [
            {
                "descricao": "LEITE INT PARM 1L",
                "quantidade": 2,
                "unidade": "UN",
                "preco_unitario": 5.49,
                "preco_total": 10.98,
            },
            {
                "descricao": "BANANA PRATA KG",
                "quantidade": 0.512,
                "unidade": "KG",
                "preco_unitario": 7.9,
                "preco_total": 4.05,
            },
        ],
        "total": 15.03,
        "chave_acesso": CHAVE_VALIDA,
    }
    nota.update(alteracoes)
    return nota


def test_nota_valida_e_aceita():
    nota = Nota(**nota_valida())

    assert nota.total == 15.03
    assert nota.itens[0].descricao == "LEITE INT PARM 1L"


def test_total_diferente_da_soma_dos_itens_e_rejeitado():
    with pytest.raises(ValidationError, match="soma dos itens"):
        Nota(**nota_valida(total=20.00))


def test_preco_total_do_item_inconsistente_e_rejeitado():
    dados = nota_valida()
    dados["itens"][0]["preco_total"] = 12.00

    with pytest.raises(ValidationError, match="quantidade x preco_unitario"):
        Nota(**dados)


def test_nota_sem_itens_e_rejeitada():
    with pytest.raises(ValidationError):
        Nota(**nota_valida(itens=[], total=1.0))


def test_chave_de_acesso_com_espacos_e_normalizada_para_digitos():
    agrupada = " ".join(CHAVE_VALIDA[i : i + 4] for i in range(0, 44, 4))

    nota = Nota(**nota_valida(chave_acesso=agrupada))

    assert nota.chave_acesso == CHAVE_VALIDA


def test_chave_de_acesso_com_tamanho_errado_e_rejeitada():
    with pytest.raises(ValidationError, match="44 dígitos"):
        Nota(**nota_valida(chave_acesso=CHAVE_VALIDA[:-1]))


def test_cnpj_fora_do_formato_e_rejeitado():
    with pytest.raises(ValidationError, match="cnpj"):
        Nota(**nota_valida(cnpj="12345678000190"))


def test_campos_opcionais_podem_ser_nulos():
    nota = Nota(**nota_valida(cnpj=None, chave_acesso=None))

    assert nota.cnpj is None
    assert nota.chave_acesso is None


def test_unidade_desconhecida_e_rejeitada():
    dados = nota_valida()
    dados["itens"][0]["unidade"] = "METRO"

    with pytest.raises(ValidationError):
        Nota(**dados)
