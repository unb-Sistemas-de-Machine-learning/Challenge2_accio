import pytest
from pydantic import ValidationError

from gerador.esquema import Nota

CHAVE_VALIDA = "35261112345678000190650010000123410001234512"


def nota_valida(**alteracoes) -> dict:
    nota = {
        "data": "2026-11-20",
        "itens": [
            {"descricao": "LEITE INT PARM 1L", "quantidade": 2, "unidade": "UN"},
            {"descricao": "BANANA PRATA KG", "quantidade": 0.512, "unidade": "KG"},
        ],
        "chave_acesso": CHAVE_VALIDA,
    }
    nota.update(alteracoes)
    return nota


def test_nota_valida_e_aceita():
    nota = Nota(**nota_valida())

    assert len(nota.itens) == 2
    assert nota.itens[0].descricao == "LEITE INT PARM 1L"


def test_nota_so_expoe_data_itens_e_chave_de_acesso():
    nota = Nota(**nota_valida())

    assert set(nota.model_dump()) == {"data", "itens", "chave_acesso"}
    assert set(nota.itens[0].model_dump()) == {"descricao", "quantidade", "unidade"}


def test_nota_sem_itens_e_rejeitada():
    with pytest.raises(ValidationError):
        Nota(**nota_valida(itens=[]))


def test_quantidade_nao_positiva_e_rejeitada():
    dados = nota_valida()
    dados["itens"][0]["quantidade"] = 0

    with pytest.raises(ValidationError):
        Nota(**dados)


def test_chave_de_acesso_com_espacos_e_normalizada_para_digitos():
    agrupada = " ".join(CHAVE_VALIDA[i : i + 4] for i in range(0, 44, 4))

    nota = Nota(**nota_valida(chave_acesso=agrupada))

    assert nota.chave_acesso == CHAVE_VALIDA


def test_chave_de_acesso_com_tamanho_errado_e_rejeitada():
    with pytest.raises(ValidationError, match="44 dígitos"):
        Nota(**nota_valida(chave_acesso=CHAVE_VALIDA[:-1]))


def test_chave_de_acesso_pode_ser_nula():
    nota = Nota(**nota_valida(chave_acesso=None))

    assert nota.chave_acesso is None


def test_unidade_desconhecida_e_rejeitada():
    dados = nota_valida()
    dados["itens"][0]["unidade"] = "METRO"

    with pytest.raises(ValidationError):
        Nota(**dados)


def test_chave_de_acesso_digitada_como_numero_vira_texto():
    nota = Nota(**nota_valida(chave_acesso=int(CHAVE_VALIDA)))

    assert nota.chave_acesso == CHAVE_VALIDA


@pytest.mark.parametrize("valor", [True, 3.5, ["1"]])
def test_chave_de_acesso_de_outro_tipo_e_rejeitada_sem_quebrar(valor):
    with pytest.raises(ValidationError, match="chave_acesso"):
        Nota(**nota_valida(chave_acesso=valor))
