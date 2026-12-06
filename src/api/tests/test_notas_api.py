import pytest
from fastapi.testclient import TestClient

from app import main
from app.database import obter_conexao, obter_conexao_de_conta
from app.migracoes import aplicar_migracoes
from app.servicos.ocr import ImagemIlegivel, ResultadoDoOcr, obter_servico_de_ocr

JPEG = {"imagem": ("nota.jpg", b"\xff\xd8\xff-1", "image/jpeg")}
NOTA = {
    "data": "2026-11-20",
    "itens": [{"descricao": "LEITE INT 1L", "quantidade": 2, "unidade": "UN"}],
    "chave_acesso": "35261112345678000190650010000123410001234512",
}


class OcrFalso:
    def __init__(self, nota=NOTA, motivo=None, erro=None):
        self.nota, self.motivo, self.erro = nota, motivo, erro

    def ler(self, conteudo: bytes) -> ResultadoDoOcr:
        if self.erro:
            raise self.erro
        return ResultadoDoOcr(
            nota=self.nota, motivo_da_invalidez=self.motivo, segundos=0.1
        )


@pytest.fixture
def cliente(conexao, monkeypatch, token_usuario_legado):
    monkeypatch.delenv("MOCK", raising=False)
    aplicar_migracoes(conexao)
    main.app.dependency_overrides[obter_conexao] = lambda: conexao
    main.app.dependency_overrides[obter_conexao_de_conta] = lambda: conexao
    main.app.dependency_overrides[obter_servico_de_ocr] = lambda: OcrFalso()
    yield TestClient(main.app, headers=token_usuario_legado)
    main.app.dependency_overrides.clear()


def test_fluxo_enviar_confirmar_e_ver_na_despensa(cliente):
    enviada = cliente.post("/notas", files=JPEG)
    assert enviada.status_code == 201
    rascunho = enviada.json()
    assert rascunho["repetida"] is False
    assert cliente.get("/despensa").json() == []

    item = rascunho["itens"][0]
    confirmada = cliente.post(
        f"/notas/{rascunho['nota_id']}/confirmar",
        json={
            "itens": [
                {
                    "item_id": item["id"],
                    "descricao": "LEITE INTEGRAL 1L",
                    "quantidade": 2,
                    "unidade": "UN",
                }
            ]
        },
    )

    assert confirmada.status_code == 200
    assert confirmada.json()["correcoes_registradas"] == 1
    assert [i["nome"] for i in cliente.get("/despensa").json()] == ["LEITE INTEGRAL 1L"]
    assert cliente.get(f"/notas/{rascunho['nota_id']}").json()["status"] == "confirmada"


def test_item_ocr_incompleto_pode_ser_corrigido_antes_de_confirmar(cliente):
    main.app.dependency_overrides[obter_servico_de_ocr] = lambda: OcrFalso(
        nota={
            "data": "2026-11-20",
            "itens": [{"descricao": None, "quantidade": None, "unidade": "UN"}],
            "chave_acesso": None,
        }
    )

    enviada = cliente.post("/notas", files=JPEG)

    assert enviada.status_code == 201
    item = enviada.json()["itens"][0]
    assert item["descricao"] is None
    assert item["quantidade"] is None

    confirmada = cliente.post(
        f"/notas/{enviada.json()['nota_id']}/confirmar",
        json={
            "itens": [
                {
                    "item_id": item["id"],
                    "descricao": "ARROZ",
                    "quantidade": 1,
                    "unidade": "UN",
                }
            ]
        },
    )

    assert confirmada.status_code == 200
    assert [produto["nome"] for produto in cliente.get("/despensa").json()] == ["ARROZ"]


def test_nota_repetida_responde_200_com_o_id_da_existente(cliente):
    primeira = cliente.post("/notas", files=JPEG).json()

    segunda = cliente.post("/notas", files=JPEG)

    assert segunda.status_code == 200
    assert segunda.json()["repetida"] is True
    assert segunda.json()["nota_repetida_id"] == primeira["nota_id"]


def test_mesma_nota_pode_ser_enviada_por_contas_diferentes(cliente):
    sessao = cliente.post(
        "/auth/cadastro",
        json={"email": "outra@example.com", "senha": "senha-segura-123"},
    ).json()

    primeira = cliente.post("/notas", files=JPEG)
    segunda = cliente.post(
        "/notas",
        files=JPEG,
        headers={"Authorization": f"Bearer {sessao['access_token']}"},
    )

    assert primeira.status_code == 201
    assert segunda.status_code == 201
    assert primeira.json()["repetida"] is False
    assert segunda.json()["repetida"] is False


def test_nota_de_outra_conta_nao_pode_ser_consultada(cliente):
    nota = cliente.post("/notas", files=JPEG).json()
    sessao = cliente.post(
        "/auth/cadastro",
        json={"email": "outra@example.com", "senha": "senha-segura-123"},
    ).json()

    resposta = cliente.get(
        f"/notas/{nota['nota_id']}",
        headers={"Authorization": f"Bearer {sessao['access_token']}"},
    )

    assert resposta.status_code == 404
    assert resposta.json()["codigo"] == "nota_nao_encontrada"


def test_descartar_e_depois_confirmar_da_409(cliente):
    nota_id = cliente.post("/notas", files=JPEG).json()["nota_id"]

    assert cliente.post(f"/notas/{nota_id}/descartar").json()["status"] == "descartada"
    resposta = cliente.post(f"/notas/{nota_id}/confirmar", json={"itens": []})

    assert resposta.status_code == 409
    assert resposta.json()["codigo"] == "estado_invalido"


def test_nota_inexistente_responde_404(cliente):
    assert cliente.get("/notas/999").json()["codigo"] == "nota_nao_encontrada"


def test_arquivo_que_nao_e_imagem_responde_415(cliente):
    resposta = cliente.post(
        "/notas", files={"imagem": ("nota.pdf", b"%PDF", "application/pdf")}
    )

    assert resposta.status_code == 415


def test_ocr_sem_nota_valida_responde_422_e_nao_grava(cliente, conexao):
    main.app.dependency_overrides[obter_servico_de_ocr] = lambda: OcrFalso(
        nota=None, motivo="itens.0.unidade: valor inválido"
    )

    resposta = cliente.post("/notas", files=JPEG)

    assert resposta.status_code == 422
    assert resposta.json()["codigo"] == "nota_ilegivel"
    assert conexao.execute("SELECT count(*) FROM notas").fetchone()[0] == 0


def test_imagem_corrompida_responde_422(cliente):
    main.app.dependency_overrides[obter_servico_de_ocr] = lambda: OcrFalso(
        erro=ImagemIlegivel("o arquivo não é uma imagem legível")
    )

    assert cliente.post("/notas", files=JPEG).json()["codigo"] == "imagem_invalida"
