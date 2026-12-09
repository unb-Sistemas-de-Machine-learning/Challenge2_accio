import inspect

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app import modelos
from app.database import obter_conexao_de_conta
from app.exportar_openapi import ARQUIVO_DO_CONTRATO, gerar_contrato
from app.main import app

client = TestClient(app)
JPEG = ("nota.jpg", b"\xff\xd8\xff", "image/jpeg")

MODELOS_COM_EXEMPLO = [
    classe
    for _, classe in inspect.getmembers(modelos, inspect.isclass)
    if issubclass(classe, BaseModel)
    and classe.__module__ == modelos.__name__
    and "examples" in (classe.model_config.get("json_schema_extra") or {})
]


@pytest.fixture
def cliente_autenticado(token_usuario_legado):
    client.headers.update(token_usuario_legado)
    yield
    client.headers.pop("Authorization", None)


@pytest.fixture
def sem_conexao_de_conta(monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, obter_conexao_de_conta, lambda: None)


@pytest.fixture
def com_mock(monkeypatch, cliente_autenticado):
    monkeypatch.setenv("MOCK", "1")


@pytest.mark.parametrize("classe", MODELOS_COM_EXEMPLO, ids=lambda c: c.__name__)
def test_exemplos_do_contrato_validam_contra_o_proprio_modelo(classe):
    for exemplo in classe.model_config["json_schema_extra"]["examples"]:
        classe.model_validate(exemplo)


def test_os_modelos_de_resposta_principais_tem_exemplo():
    nomes = {classe.__name__ for classe in MODELOS_COM_EXEMPLO}

    assert {
        "ItemDespensa",
        "RascunhoDeNota",
        "NotaConfirmada",
        "NotaLida",
        "RespostaDeChat",
        "HistoricoDoChat",
        "Erro",
    } <= nomes


def test_openapi_json_do_repositorio_esta_atualizado():
    assert ARQUIVO_DO_CONTRATO.read_text(encoding="utf-8") == gerar_contrato(), (
        "O contrato mudou: rode `python -m app.exportar_openapi` e comite o arquivo"
    )


@pytest.mark.parametrize(
    ("metodo", "rota", "pedido", "status"),
    [
        ("get", "/despensa", {}, 200),
        ("get", "/despensa/vencimentos?dias=5", {}, 200),
        (
            "post",
            "/despensa/itens",
            {"json": {"nome": "arroz", "quantidade": 1, "unidade": "KG"}},
            201,
        ),
        ("patch", "/despensa/itens/7", {"json": {"quantidade": 3}}, 200),
        ("delete", "/despensa/itens/7", {}, 204),
        ("post", "/notas", {"files": {"imagem": JPEG}}, 201),
        ("get", "/notas/12", {}, 200),
        (
            "post",
            "/notas/12/confirmar",
            {
                "json": {
                    "itens": [{"descricao": "LEITE", "quantidade": 2, "unidade": "UN"}]
                }
            },
            200,
        ),
        ("post", "/notas/12/descartar", {}, 200),
        ("post", "/ocr", {"files": {"imagem": JPEG}}, 200),
    ],
)
def test_modo_mock_responde_cada_rota_do_contrato(
    com_mock, metodo, rota, pedido, status
):
    resposta = getattr(client, metodo)(rota, **pedido)

    assert resposta.status_code == status


def test_sem_mock_as_rotas_ainda_nao_implementadas_respondem_501_no_formato_de_erro(
    monkeypatch, cliente_autenticado, sem_conexao_de_conta
):
    monkeypatch.delenv("MOCK", raising=False)

    resposta = client.post("/chat", json={"mensagem": "oi", "perfil": "pratico"})

    assert resposta.status_code == 501
    assert resposta.json()["codigo"] == "nao_implementado"


def test_mock_devolve_o_id_pedido_na_url(com_mock):
    assert client.get("/notas/99").json()["nota_id"] == 99


def test_confirmacao_no_mock_retorna_todos_os_itens_enviados(com_mock):
    itens = [
        {"item_id": 31, "descricao": "LEITE", "quantidade": 2, "unidade": "UN"},
        {"item_id": 32, "descricao": "ARROZ", "quantidade": 1, "unidade": "KG"},
        {
            "item_id": 33,
            "descricao": "PEITO DE FRANGO",
            "quantidade": 1,
            "unidade": "KG",
        },
    ]

    resposta = client.post("/notas/12/confirmar", json={"itens": itens})

    assert resposta.status_code == 200
    produtos = resposta.json()["itens_na_despensa"]
    assert [produto["nome"] for produto in produtos] == [
        "LEITE",
        "ARROZ",
        "PEITO DE FRANGO",
    ]


def test_mock_do_chat_devolve_detalhes_da_receita_e_nutricao(
    com_mock, sem_conexao_de_conta
):
    resposta = client.post(
        "/chat",
        json={
            "mensagem": "Quero uma receita rápida",
            "perfil": "nutricao",
            "salvar_historico": False,
        },
    )

    assert resposta.status_code == 200
    receita = resposta.json()["receitas_citadas"][0]
    assert receita["titulo"] == "Arroz frito com ovo"
    assert receita["ingredientes_que_tenho"][0] == {
        "nome": "arroz cozido",
        "quantidade": "2 xícaras (300 g)",
    }
    assert receita["ingredientes_que_faltam"][0] == {
        "nome": "shoyu",
        "quantidade": "1 colher de sopa",
    }
    assert receita["porcoes"] == 2
    assert receita["tempo_preparo_min"] == 20
    assert "2 ovos" in receita["modo_preparo"][1]
    assert receita["valores_nutricionais"]["calorias_kcal"] == 420
    assert receita["valores_nutricionais"]["estimada"] is True


def test_mock_registra_uso_e_aplica_desconto_sem_alterar_despensa(com_mock):
    receita = modelos.ReceitaCitada.model_config["json_schema_extra"]["examples"][0]
    registro = client.post(
        "/receitas/usos",
        json={"receita": receita, "mostrar_nutricao": True},
    )

    assert registro.status_code == 201
    uso_id = registro.json()["id"]

    previa = client.post(f"/receitas/usos/{uso_id}/previsualizar-desconto")
    assert previa.status_code == 200
    assert previa.json()["descontados"] == []
    assert previa.json()["ignorados"][0]["motivo"] == "modo_mock_sem_despensa"
    assert client.get("/receitas/usos").json()[0]["desconto"] is None

    primeira = client.post(f"/receitas/usos/{uso_id}/descontar")
    segunda = client.post(f"/receitas/usos/{uso_id}/descontar")

    assert primeira.status_code == 200
    assert primeira.json() == segunda.json()
    assert client.get("/receitas/usos").json()[0]["desconto"] == primeira.json()


def test_mock_mantem_apenas_sete_usos_mais_recentes(com_mock):
    receita = modelos.ReceitaCitada.model_config["json_schema_extra"]["examples"][0]
    ids = []
    for _ in range(8):
        resposta = client.post("/receitas/usos", json={"receita": receita})
        assert resposta.status_code == 201
        ids.append(resposta.json()["id"])

    historico = client.get("/receitas/usos")

    assert [uso["id"] for uso in historico.json()] == list(reversed(ids[-7:]))


def test_editar_nome_tbca_da_despensa_no_mock(com_mock):
    atualizada = client.patch(
        "/despensa/itens/7",
        json={"nome_tbca": "Leite, de vaca, desnatado"},
    )
    assert atualizada.status_code == 200
    assert atualizada.json()["nome_tbca"] == "Leite, de vaca, desnatado"

    limpa = client.patch("/despensa/itens/7", json={"nome_tbca": None})
    assert limpa.status_code == 200
    assert limpa.json()["nome_tbca"] is None


def test_enviar_arquivo_que_nao_e_imagem_responde_415(com_mock):
    resposta = client.post(
        "/notas", files={"imagem": ("nota.pdf", b"%PDF", "application/pdf")}
    )

    assert resposta.status_code == 415
    assert resposta.json()["codigo"] == "tipo_nao_aceito"


def test_enviar_nota_sem_arquivo_responde_422(com_mock):
    assert client.post("/notas").status_code == 422


def test_quantidade_zero_e_recusada(com_mock):
    resposta = client.post(
        "/despensa/itens", json={"nome": "arroz", "quantidade": 0, "unidade": "KG"}
    )

    assert resposta.status_code == 422
    assert resposta.json()["codigo"] == "dados_invalidos"
    assert resposta.json()["detalhe"] == "Quantidade: deve ser maior que 0."


def test_quantidade_muito_grande_tem_erro_compreensivel(com_mock):
    resposta = client.post(
        "/despensa/itens",
        json={"nome": "arroz", "quantidade": 99_999_999_999, "unidade": "KG"},
    )

    assert resposta.status_code == 422
    assert "7 dígitos inteiros e 3 casas decimais" in resposta.json()["detalhe"]
    assert "9.999.999,999" in resposta.json()["detalhe"]


def test_quantidade_no_limite_e_aceita(com_mock):
    resposta = client.post(
        "/despensa/itens",
        json={"nome": "arroz", "quantidade": 9_999_999.999, "unidade": "KG"},
    )

    assert resposta.status_code == 201


def test_quantidade_com_casas_decimais_excedentes_tem_erro_compreensivel(com_mock):
    resposta = client.post(
        "/despensa/itens",
        json={"nome": "arroz", "quantidade": 1.2345, "unidade": "KG"},
    )

    assert resposta.status_code == 422
    assert "7 dígitos inteiros e 3 casas decimais" in resposta.json()["detalhe"]


def test_unidade_fora_da_lista_e_recusada(com_mock):
    resposta = client.post(
        "/despensa/itens", json={"nome": "arroz", "quantidade": 1, "unidade": "SACO"}
    )

    assert resposta.status_code == 422


def test_perfil_invalido_no_chat_e_recusado(com_mock, sem_conexao_de_conta):
    resposta = client.post("/chat", json={"mensagem": "oi", "perfil": "gourmet"})

    assert resposta.status_code == 422


def test_erros_de_validacao_do_login_sao_exibidos_em_portugues(
    sem_conexao_de_conta,
):
    resposta = client.post(
        "/auth/login",
        json={"email": "invalido", "senha": "123"},
    )

    assert resposta.status_code == 422
    detalhe = resposta.json()["detalhe"]
    assert detalhe == (
        "E-mail: informe um endereço de e-mail válido.\n"
        "Senha: deve conter pelo menos 8 caracteres."
    )


def test_item_de_lista_aparece_com_o_numero(com_mock):
    resposta = client.post(
        "/notas/1/confirmar",
        json={"itens": [{"descricao": "ARROZ", "quantidade": 0, "unidade": "KG"}]},
    )

    assert resposta.status_code == 422
    assert (
        "Itens, item 1, quantidade: deve ser maior que 0." in resposta.json()["detalhe"]
    )


def test_json_quebrado_tem_mensagem_em_portugues(sem_conexao_de_conta):
    resposta = client.post(
        "/auth/login",
        content="{oops",
        headers={"Content-Type": "application/json"},
    )

    assert resposta.status_code == 422
    assert (
        resposta.json()["detalhe"] == "Os dados enviados não estão num formato válido."
    )


def test_rota_inexistente_responde_em_portugues():
    resposta = client.get("/nao-existe")

    assert resposta.status_code == 404
    assert resposta.json() == {
        "codigo": "http_404",
        "detalhe": (
            "Isso não está funcionando agora. "
            "Seus dados estão seguros; tente de novo mais tarde."
        ),
    }


def test_metodo_errado_responde_em_portugues():
    resposta = client.delete("/perfil")

    assert resposta.status_code == 405
    assert resposta.json()["codigo"] == "http_405"
