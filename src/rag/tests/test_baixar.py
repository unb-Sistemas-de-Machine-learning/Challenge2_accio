import zipfile

import pytest

from receitas.baixar import (
    ARQUIVO_NO_PACOTE,
    baixar_pacote,
    extrair_receitas,
    sha256_do_arquivo,
)


def test_baixar_pacote_grava_quando_o_hash_confere(tmp_path):
    origem = tmp_path / "origem.zip"
    origem.write_bytes(b"conteudo")
    pacote = tmp_path / "saida" / "pacote.zip"

    baixar_pacote(origem.as_uri(), pacote, sha256_do_arquivo(origem))

    assert pacote.read_bytes() == b"conteudo"


def test_baixar_pacote_recusa_hash_diferente(tmp_path):
    origem = tmp_path / "origem.zip"
    origem.write_bytes(b"adulterado")
    pacote = tmp_path / "saida" / "pacote.zip"

    with pytest.raises(ValueError, match="Hash diferente"):
        baixar_pacote(origem.as_uri(), pacote, "0" * 64)

    assert list(pacote.parent.iterdir()) == []


def test_baixar_pacote_nao_baixa_de_novo(tmp_path):
    pacote = tmp_path / "pacote.zip"
    pacote.write_bytes(b"conteudo")

    baixar_pacote("file:///nao/existe", pacote, sha256_do_arquivo(pacote))

    assert pacote.read_bytes() == b"conteudo"


def test_extrair_receitas_extrai_so_o_csv_completo(tmp_path):
    pacote = tmp_path / "pacote.zip"
    with zipfile.ZipFile(pacote, "w") as zip_receitas:
        zip_receitas.writestr(ARQUIVO_NO_PACOTE, "uid\tname\n")
        zip_receitas.writestr("../fora.txt", "x")
    destino = tmp_path / "destino"
    destino.mkdir()

    csv_receitas = extrair_receitas(pacote, destino)

    assert csv_receitas.read_text() == "uid\tname\n"
    assert list(destino.iterdir()) == [csv_receitas]
    assert not (tmp_path / "fora.txt").exists()
