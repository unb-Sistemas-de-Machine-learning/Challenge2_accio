from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers.ocr import CABECALHO_DO_TEMPO
from app.servicos import ocr as servico_ocr
from app.servicos.ocr import ImagemIlegivel, ResultadoDoOcr, obter_servico_de_ocr

JPEG = {"imagem": ("nota.jpg", b"\xff\xd8\xff", "image/jpeg")}
NOTA = {
    "data": "2026-11-20",
    "itens": [{"descricao": "LEITE INT 1L", "quantidade": 2, "unidade": "UN"}],
    "chave_acesso": None,
}


class OcrFalso:
    def __init__(self, resultado=None, erro=None):
        self.resultado = resultado
        self.erro = erro
        self.recebido = None

    def ler(self, conteudo: bytes) -> ResultadoDoOcr:
        self.recebido = conteudo
        if self.erro:
            raise self.erro
        return self.resultado


@pytest.fixture
def cliente(monkeypatch, token_usuario_legado):
    monkeypatch.delenv("MOCK", raising=False)
    yield TestClient(app, headers=token_usuario_legado)
    app.dependency_overrides.clear()


def _com_servico(servico):
    app.dependency_overrides[obter_servico_de_ocr] = lambda: servico


def test_devolve_a_nota_lida_e_o_tempo_no_cabecalho(cliente):
    ocr = OcrFalso(ResultadoDoOcr(NOTA, None, 1.234))
    _com_servico(ocr)

    resposta = cliente.post("/ocr", files=JPEG)

    assert resposta.status_code == 200
    assert resposta.json()["itens"][0]["descricao"] == "LEITE INT 1L"
    assert resposta.headers[CABECALHO_DO_TEMPO] == "1.23"
    assert ocr.recebido == b"\xff\xd8\xff"


def test_nota_ilegivel_responde_422_com_o_motivo(cliente):
    _com_servico(OcrFalso(ResultadoDoOcr(None, "estrutura incompleta", 0.8)))

    resposta = cliente.post("/ocr", files=JPEG)

    assert resposta.status_code == 422
    assert resposta.json()["codigo"] == "nota_ilegivel"
    assert "estrutura incompleta" in resposta.json()["detalhe"]


@pytest.mark.parametrize("quantidade", [0.0001, 1e12])
def test_quantidade_impossivel_lida_pelo_ocr_responde_422(cliente, quantidade):
    item = {"descricao": "X", "quantidade": quantidade, "unidade": "UN"}
    _com_servico(OcrFalso(ResultadoDoOcr({**NOTA, "itens": [item]}, None, 1)))

    resposta = cliente.post("/ocr", files=JPEG)

    assert resposta.status_code == 422
    assert resposta.json()["codigo"] == "nota_ilegivel"


def test_arquivo_que_nao_e_imagem_legivel_responde_422(cliente):
    _com_servico(OcrFalso(erro=ImagemIlegivel("o arquivo não é uma imagem legível")))

    resposta = cliente.post("/ocr", files=JPEG)

    assert resposta.status_code == 422
    assert resposta.json()["codigo"] == "imagem_invalida"


def test_tipo_de_arquivo_errado_responde_415_antes_de_ler(cliente):
    ocr = OcrFalso(ResultadoDoOcr(NOTA, None, 1))
    _com_servico(ocr)

    resposta = cliente.post(
        "/ocr", files={"imagem": ("nota.pdf", b"%PDF", "application/pdf")}
    )

    assert resposta.status_code == 415
    assert ocr.recebido is None


def test_sem_modelo_carregado_responde_501_com_orientacao(cliente):
    _com_servico(None)

    resposta = cliente.post("/ocr", files=JPEG)

    assert resposta.status_code == 501
    assert "OCR_REVISAO" in resposta.json()["detalhe"]


def test_mock_tem_prioridade_sobre_o_modelo(cliente, monkeypatch):
    monkeypatch.setenv("MOCK", "1")
    ocr = OcrFalso(ResultadoDoOcr(NOTA, None, 1))
    _com_servico(ocr)

    resposta = cliente.post("/ocr", files=JPEG)

    assert resposta.status_code == 200
    assert ocr.recebido is None


def test_sem_revisao_definida_o_servico_nao_e_carregado(monkeypatch):
    monkeypatch.delenv(servico_ocr.VARIAVEL_DA_REVISAO, raising=False)

    assert servico_ocr.carregar_servico_de_ocr() is None


def test_subida_em_modo_mock_nao_carrega_o_modelo(monkeypatch):
    monkeypatch.setenv("MOCK", "1")
    monkeypatch.setenv(
        "JWT_SECRET_KEY", "segredo-de-teste-com-tamanho-suficiente-123456"
    )
    monkeypatch.setenv(servico_ocr.VARIAVEL_DA_REVISAO, "r3")

    with TestClient(app) as cliente:
        assert cliente.app.state.ocr is None


def test_subida_sem_chave_jwt_falha_com_mensagem_clara(monkeypatch):
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)

    with (
        pytest.raises(RuntimeError, match="JWT_SECRET_KEY deve ter ao menos"),
        TestClient(app),
    ):
        pass


def test_pasta_dos_pesos_tem_padrao_fora_do_codigo():
    assert not Path(servico_ocr.PASTA_PADRAO).is_absolute()


def test_o_marcador_de_token_desconhecido_nao_chega_ao_nome_do_item():
    item = {"descricao": "LENTILHA T<unk> CAMIL", "quantidade": 1, "unidade": "UN"}
    resultado = ResultadoDoOcr({**NOTA, "itens": [item]}, None, 0.1)

    nota, _ = servico_ocr.ler_nota(OcrFalso(resultado), b"foto")

    assert nota.itens[0].descricao == "LENTILHA T CAMIL"
