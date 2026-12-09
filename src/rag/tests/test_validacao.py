import pytest

from receitas.validacao import COLUNAS_ESPERADAS, ErroDeFormato, validar_arquivo


def escrever(caminho, colunas, linhas):
    texto = "\t".join(colunas) + "\n"
    texto += "".join("\t".join(linha) + "\n" for linha in linhas)
    caminho.write_text(texto, encoding="utf-8")
    return caminho


def receita(nome, ingredientes="1.0 egg"):
    return [nome, nome, "", "", "egg", ingredientes, "boil the egg ."]


def test_arquivo_valido_devolve_o_relatorio(tmp_path):
    caminho = escrever(tmp_path / "ok.csv", COLUNAS_ESPERADAS, [receita("a")])

    assert validar_arquivo(caminho).lidas == 1


def test_coluna_faltando_falha_dizendo_qual(tmp_path):
    colunas = [c for c in COLUNAS_ESPERADAS if c != "ner"]
    caminho = escrever(tmp_path / "sem_ner.csv", colunas, [])

    with pytest.raises(ErroDeFormato, match="faltam colunas: ner"):
        validar_arquivo(caminho)


def test_arquivo_sem_receitas_falha(tmp_path):
    caminho = escrever(tmp_path / "vazio.csv", COLUNAS_ESPERADAS, [])

    with pytest.raises(ErroDeFormato, match="nenhuma receita"):
        validar_arquivo(caminho)


def test_muitas_receitas_sem_ingredientes_falha_com_o_motivo(tmp_path):
    linhas = [receita("a"), receita("b", "none none"), receita("c", "none none")]
    caminho = escrever(tmp_path / "ruim.csv", COLUNAS_ESPERADAS, linhas)

    with pytest.raises(ErroDeFormato, match=r"só 33%.*sem_ingredientes: 2"):
        validar_arquivo(caminho)
