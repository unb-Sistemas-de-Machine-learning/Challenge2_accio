import pytest

from treino.entrada import (
    ARQUIVO_DA_ENTRADA,
    ENTRADA_PADRAO,
    Entrada,
    gravar_entrada,
    ler_entrada,
)


def test_pesos_antigos_sem_o_arquivo_usam_a_entrada_padrao(tmp_path):
    assert ler_entrada(tmp_path) == ENTRADA_PADRAO == Entrada(1280, 960)


def test_a_entrada_gravada_e_lida_de_volta(tmp_path):
    gravar_entrada(tmp_path, Entrada(1792, 1344))

    assert (tmp_path / ARQUIVO_DA_ENTRADA).is_file()
    assert ler_entrada(tmp_path) == Entrada(1792, 1344)


def test_o_tamanho_segue_a_convencao_do_processador():
    assert Entrada(1792, 1344).tamanho == {"height": 1792, "width": 1344}


@pytest.mark.parametrize("altura,largura", [(0, 960), (1280, -32), (1300, 960)])
def test_recusa_tamanho_que_o_encoder_nao_divide(altura, largura):
    with pytest.raises(ValueError):
        Entrada(altura, largura)
