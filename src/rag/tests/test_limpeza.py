import pytest

from receitas.limpeza import (
    ARQUIVO_DE_EXCLUSOES,
    EM_HOLANDES,
    NA_LISTA_DE_EXCLUSAO,
    SEM_CAMPO_OBRIGATORIO,
    SEM_INGREDIENTES,
    SEM_PREPARO,
    calcular_hash,
    em_holandes,
    ler_exclusoes,
    limpar_ingredientes,
    preparar_receita,
    preparo_inutilizavel,
)

PREPARO_LONGO = "boil the water and add the pasta to the pot . " * 5


def test_remove_itens_invalidos_e_os_nomes_na_mesma_posicao():
    limpos = limpar_ingredientes(
        "1.0 egg, none none, , 2.0 cup milk", "egg, none, , milk"
    )

    assert limpos == ("1.0 egg, 2.0 cup milk", "egg, milk")


def test_nao_mexe_no_ner_quando_as_listas_nao_se_alinham():
    assert limpar_ingredientes("1.0 egg, none none", "egg") == ("1.0 egg", "egg")


@pytest.mark.parametrize(
    "preparo",
    [
        "read up on http //bit.ly/abc",
        "ingredients list only for private use",
        "www.exemplo.com",
    ],
)
def test_preparo_so_com_link_ou_aviso_e_inutilizavel(preparo):
    assert preparo_inutilizavel(preparo)


@pytest.mark.parametrize(
    "preparo",
    [
        "boil the egg .",
        PREPARO_LONGO + "more at http //exemplo.com",
    ],
)
def test_preparo_util_e_mantido(preparo):
    assert not preparo_inutilizavel(preparo)


@pytest.mark.parametrize(
    "preparo",
    [
        "snijd een ui en bak met zout in het vet",
        "saus maken, op pasta, plakje rauwe ham erop. meng en schep op de borden",
    ],
)
def test_detecta_preparo_em_holandes(preparo):
    assert em_holandes(preparo)


@pytest.mark.parametrize(
    "preparo",
    [
        PREPARO_LONGO,
        "make the creme de cassis and pour it into the glass",
        "",
    ],
)
def test_nao_marca_preparo_em_ingles_como_holandes(preparo):
    assert not em_holandes(preparo)


def linha(**campos):
    return {
        "uid": "u1",
        "name": "boiled egg",
        "description": "",
        "link": "",
        "ner": "egg",
        "ingredients": "1.0 egg",
        "steps": "boil the egg .",
    } | campos


@pytest.mark.parametrize(
    ("campos", "motivo"),
    [
        ({"name": " "}, SEM_CAMPO_OBRIGATORIO),
        ({"ingredients": "none none, none none"}, SEM_INGREDIENTES),
        ({"steps": "read up on http //bit.ly/abc"}, SEM_PREPARO),
        ({"steps": "snijd een ui en bak met zout"}, EM_HOLANDES),
    ],
)
def test_informa_o_motivo_do_descarte(campos, motivo):
    assert preparar_receita(linha(**campos)) == (None, motivo)


def test_receita_valida_usa_hash_do_texto_original():
    receita, motivo = preparar_receita(
        linha(ingredients="1.0 egg, none none", ner="egg, none")
    )

    assert motivo is None
    assert receita["ingredientes_texto"] == "1.0 egg"
    assert receita["descricao"] is None
    assert receita["hash"] == calcular_hash("boiled egg", "1.0 egg, none none")


def test_lista_de_exclusao_tem_motivo_e_nao_repete_uid():
    exclusoes = ler_exclusoes()
    linhas = len(ARQUIVO_DE_EXCLUSOES.read_text(encoding="utf-8").splitlines()) - 1

    assert len(exclusoes) == linhas
    assert all(uid and motivo for uid, motivo in exclusoes.items())


def test_descarta_receita_da_lista_de_exclusao():
    uid = next(iter(ler_exclusoes()))

    assert preparar_receita(linha(uid=uid)) == (None, NA_LISTA_DE_EXCLUSAO)
