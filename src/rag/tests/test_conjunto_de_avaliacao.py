import json
import re
from pathlib import Path

import pytest

ARQUIVO = Path(__file__).resolve().parents[1] / "avaliacao" / "consultas.json"
HASH = re.compile(r"^[0-9a-f]{64}$")
TEMAS = {
    "ingrediente",
    "culinaria",
    "tipo",
    "restricao",
    "intencao",
    "erro",
    "despensa",
}


@pytest.fixture(scope="module")
def consultas() -> list[dict]:
    return json.loads(ARQUIVO.read_text(encoding="utf-8"))["consultas"]


def test_tem_cerca_de_30_consultas_com_ids_unicos(consultas):
    ids = [c["id"] for c in consultas]

    assert 28 <= len(consultas) <= 35
    assert len(ids) == len(set(ids))


def test_cada_consulta_tem_pedido_em_ingles_criterio_e_tema(consultas):
    for c in consultas:
        assert c["en"].strip(), c["id"]
        assert len(c["criterio"]) > 20, c["id"]
        assert c["tema"] in TEMAS, c["id"]


def test_relevantes_e_nao_relevantes_sao_hashes_validos_e_nao_se_misturam(consultas):
    for c in consultas:
        relevantes = [r["hash"] for r in c["relevantes"]]
        recusados = [r["hash"] for r in c["julgados_nao_relevantes"]]

        assert relevantes, c["id"]
        assert all(HASH.match(h) for h in relevantes + recusados), c["id"]
        assert len(set(relevantes + recusados)) == len(relevantes) + len(recusados)
        assert len(relevantes) + len(recusados) == c["candidatos_julgados"], c["id"]


def test_o_pedido_em_portugues_so_falta_nas_consultas_com_erro_de_digitacao(consultas):
    sem_portugues = {c["id"] for c in consultas if c["pt"] is None}

    assert sem_portugues == {c["id"] for c in consultas if c["tema"] == "erro"}
