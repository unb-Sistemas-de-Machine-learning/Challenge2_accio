import hashlib
import json
from datetime import date
from pathlib import Path

import pytest

from gerador.dataset import (
    ARQUIVO_DO_DATASET,
    SEMENTE_INICIAL_POR_DIVISAO,
    escolher_sementes,
    gerar_dataset,
    main,
    verificar_dataset,
)
from gerador.esquema import ItemNota, Nota

QUANTIDADES = {"train": 4, "validation": 2, "test": 2}


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("dataset")
    return pasta, gerar_dataset(pasta, "vteste", QUANTIDADES)


def _nota(descricao: str = "LEITE 1L", chave: str | None = None) -> Nota:
    return Nota(
        data=date(2026, 1, 1),
        itens=[ItemNota(descricao=descricao, quantidade=1, unidade="UN")],
        chave_acesso=chave,
    )


def _escrever_divisao(pasta: Path, divisao: str, notas: dict[int, Nota]) -> None:
    (pasta / divisao / "imagens").mkdir(parents=True)
    manifesto, metadados = [], []
    for semente, nota in notas.items():
        arquivo = f"imagens/nota_{semente:07d}.jpg"
        conteudo = f"imagem {divisao} {semente}".encode()
        (pasta / divisao / arquivo).write_bytes(conteudo)
        manifesto.append(
            {
                "id": f"nota_{semente:07d}",
                "semente": semente,
                "arquivo": arquivo,
                "sha256": hashlib.sha256(conteudo).hexdigest(),
            }
        )
        rotulo = json.dumps({"gt_parse": nota.model_dump(mode="json")})
        metadados.append({"file_name": arquivo, "ground_truth": rotulo})
    for nome, linhas in (("manifesto.jsonl", manifesto), ("metadata.jsonl", metadados)):
        texto = "".join(json.dumps(linha) + "\n" for linha in linhas)
        (pasta / divisao / nome).write_text(texto)


def _montar(pasta: Path, notas: dict[str, dict[int, Nota]]) -> None:
    for divisao, conteudo in notas.items():
        _escrever_divisao(pasta, divisao, conteudo)
    (pasta / "manifesto.jsonl").write_text(
        "".join("{}\n" for conteudo in notas.values() for _ in conteudo)
    )


def test_divide_nas_quantidades_pedidas(dataset):
    pasta, descricao = dataset

    for divisao, quantidade in QUANTIDADES.items():
        assert descricao["divisoes"][divisao]["notas"] == quantidade
        metadados = (pasta / divisao / "metadata.jsonl").read_text().splitlines()
        assert len(metadados) == quantidade


def test_cada_divisao_usa_a_sua_faixa_de_sementes(dataset):
    _, descricao = dataset

    for divisao, inicio in SEMENTE_INICIAL_POR_DIVISAO.items():
        faixa = descricao["divisoes"][divisao]
        assert inicio <= faixa["primeira_semente"] <= faixa["ultima_semente"]
        assert faixa["ultima_semente"] < inicio + 1_000_000


def test_manifesto_global_traz_a_divisao_e_o_caminho_a_partir_da_raiz(dataset):
    pasta, _ = dataset

    linhas = [
        json.loads(linha)
        for linha in (pasta / "manifesto.jsonl").read_text().splitlines()
    ]

    assert len(linhas) == sum(QUANTIDADES.values())
    for linha in linhas:
        assert linha["arquivo"].startswith(f"{linha['divisao']}/imagens/")
        assert (pasta / linha["arquivo"]).is_file()


def test_descricao_registra_versao_e_hash_do_manifesto(dataset):
    pasta, descricao = dataset

    gravada = json.loads((pasta / ARQUIVO_DO_DATASET).read_text())

    assert gravada == descricao
    assert gravada["versao"] == "vteste"
    manifesto = (pasta / "manifesto.jsonl").read_bytes()
    assert gravada["sha256_do_manifesto"] == hashlib.sha256(manifesto).hexdigest()


def test_dataset_gerado_passa_na_verificacao(dataset):
    pasta, _ = dataset

    assert verificar_dataset(pasta) == []


def test_recusa_pasta_que_ja_tem_dataset(dataset):
    pasta, _ = dataset

    with pytest.raises(FileExistsError):
        gerar_dataset(pasta, "outra", QUANTIDADES)


def test_linha_de_comando_verifica_o_dataset(dataset, capsys):
    pasta, _ = dataset

    main(["verificar", "--saida", str(pasta)])

    assert "sem sobreposição" in capsys.readouterr().out


def test_verificacao_acusa_chave_de_acesso_em_duas_divisoes(tmp_path):
    chave = "1" * 44
    _montar(
        tmp_path,
        {
            "train": {1: _nota("A", chave)},
            "validation": {2: _nota("B", chave)},
            "test": {3: _nota("C")},
        },
    )

    assert verificar_dataset(tmp_path) == [
        "1 chaves de acesso em comum entre train e validation"
    ]


def test_verificacao_acusa_lista_de_itens_igual_em_sementes_diferentes(tmp_path):
    _montar(
        tmp_path,
        {
            "train": {1: _nota("LEITE 1L")},
            "validation": {2: _nota("LEITE 1L")},
            "test": {3: _nota("CAFE")},
        },
    )

    assert verificar_dataset(tmp_path) == [
        "1 listas de itens idênticas em comum entre train e validation"
    ]


def test_verificacao_acusa_semente_e_id_repetidos(tmp_path):
    _montar(
        tmp_path,
        {
            "train": {1: _nota("A")},
            "validation": {1: _nota("B")},
            "test": {3: _nota("C")},
        },
    )

    problemas = verificar_dataset(tmp_path)

    assert "1 ids em comum entre train e validation" in problemas
    assert "1 sementes em comum entre train e validation" in problemas


def test_verificacao_acusa_imagem_alterada(tmp_path):
    _montar(
        tmp_path,
        {
            "train": {1: _nota("A")},
            "validation": {2: _nota("B")},
            "test": {3: _nota("C")},
        },
    )
    (tmp_path / "train" / "imagens" / "nota_0000001.jpg").write_bytes(b"outra")

    assert verificar_dataset(tmp_path) == [
        "train: hash diferente em imagens/nota_0000001.jpg"
    ]


def test_selecao_pula_semente_que_repete_chave_ou_itens_ja_vistos():
    notas = {
        10: _nota("A", "1" * 44),
        11: _nota("B", "2" * 44),
        12: _nota("A", "3" * 44),
        13: _nota("C", "1" * 44),
        14: _nota("D", "4" * 44),
    }
    inicio = SEMENTE_INICIAL_POR_DIVISAO["validation"]

    sementes = escolher_sementes(
        "validation",
        2,
        lambda semente: notas[semente - inicio + 10],
        chaves_vistas={"1" * 44},
        itens_vistos={_assinatura("A")},
    )

    assert sementes == [inicio + 1, inicio + 4]


def _assinatura(descricao: str) -> str:
    from gerador.dataset import assinatura_dos_itens

    return assinatura_dos_itens(_nota(descricao))
