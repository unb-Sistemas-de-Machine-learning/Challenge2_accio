import json

import pytest
from app.modelos import ReceitaCitada
from conftest import USUARIO, id_da_receita
from falsos import ModeloFalso

from agentes.prompts import carregar_prompt
from agentes.receitas_citadas import (
    PREPARO_NO_LINK,
    IngredienteTraduzido,
    ReceitaTraduzida,
    Traducao,
    criar_montador_de_receitas,
)


def _traduzida(id_, **mudancas) -> ReceitaTraduzida:
    base = {
        "id": id_,
        "titulo": "Arroz frito com frango",
        "descricao": "Arroz salteado com frango e ovos.",
        "ingredientes": [
            IngredienteTraduzido(nome="frango", quantidade="200 g", tenho=True),
            IngredienteTraduzido(nome="ovos", quantidade="2 unidades", tenho=False),
        ],
        "modo_preparo": ["Refogue o frango.", "Junte o arroz e os ovos."],
        "porcoes_estimadas": 2,
        "tempo_estimado_min": 25,
    }
    return ReceitaTraduzida(**{**base, **mudancas})


@pytest.fixture
def frango(receitas):
    receita_id = id_da_receita(receitas, "chicken fried rice")
    receitas.execute(
        "UPDATE receitas SET porcoes = 4, tempo_min = 30, kcal = 512.345, "
        "proteina_g = 30, carboidrato_g = 60, gordura_g = 15, acucar_g = 2 "
        "WHERE id = %s",
        (receita_id,),
    )
    receitas.execute(
        "INSERT INTO itens_despensa (nome, quantidade, unidade, origem, usuario_id) "
        "VALUES ('frango', 1, 'KG', 'manual', %s)",
        (USUARIO,),
    )
    return receita_id


def test_o_prompt_declara_a_versao():
    assert carregar_prompt("receitas_citadas")[1] == "receitas-citadas-v2"


def test_monta_a_receita_no_formato_do_contrato_com_os_numeros_do_acervo(
    abrir_conexao, frango
):
    modelo = ModeloFalso(decisoes=[Traducao(receitas=[_traduzida(frango)])])
    montar = criar_montador_de_receitas(modelo, abrir_conexao)

    (receita,) = montar([frango], [], USUARIO)

    ReceitaCitada.model_validate(receita)
    assert receita["titulo"] == "Arroz frito com frango"
    assert receita["link"].startswith("https://exemplo.test/")
    assert receita["porcoes"] == 4 and receita["tempo_preparo_min"] == 30
    assert receita["ingredientes_que_tenho"] == [
        {"nome": "frango", "quantidade": "200 g"}
    ]
    assert receita["ingredientes_que_faltam"] == [
        {"nome": "ovos", "quantidade": "2 unidades"}
    ]
    nutricao = receita["valores_nutricionais"]
    assert nutricao["calorias_kcal"] == 512.3
    assert nutricao["sodio_mg"] is None and nutricao["estimada"] is True


def test_o_llm_recebe_a_despensa_do_usuario_e_o_cruzamento_do_turno(
    abrir_conexao, frango, outro_usuario, conexao
):
    conexao.execute(
        "INSERT INTO itens_despensa (nome, quantidade, unidade, origem, usuario_id) "
        "VALUES ('caviar', 1, 'UN', 'manual', %s)",
        (outro_usuario,),
    )
    cruzamento = {"receita_id": frango, "tem": ["chicken"], "falta": ["eggs"]}
    modelo = ModeloFalso(decisoes=[Traducao(receitas=[_traduzida(frango)])])

    criar_montador_de_receitas(modelo, abrir_conexao)([frango], [cruzamento], USUARIO)

    pedido = json.loads(modelo.recebido[0][-1].content)
    assert pedido["despensa"] == ["frango"]
    assert pedido["receitas"][0]["cruzamento"] == cruzamento
    assert "chicken" in pedido["receitas"][0]["ingredientes"]


def test_sem_porcoes_e_tempo_no_acervo_vale_a_estimativa_e_sem_passos_vale_o_link(
    abrir_conexao, receitas
):
    sopa = id_da_receita(receitas, "tomato soup")
    traduzida = _traduzida(sopa, modo_preparo=[], porcoes_estimadas=3)
    modelo = ModeloFalso(decisoes=[Traducao(receitas=[traduzida])])

    (receita,) = criar_montador_de_receitas(modelo, abrir_conexao)([sopa], [], USUARIO)

    ReceitaCitada.model_validate(receita)
    assert receita["porcoes"] == 3 and receita["tempo_preparo_min"] == 25
    assert receita["modo_preparo"] == [PREPARO_NO_LINK]
    assert receita["valores_nutricionais"]["calorias_kcal"] is None


def test_mantem_a_ordem_citada_e_ignora_o_que_o_llm_nao_devolveu(
    abrir_conexao, receitas
):
    sopa = id_da_receita(receitas, "tomato soup")
    salada = id_da_receita(receitas, "grilled chicken salad")
    modelo = ModeloFalso(
        decisoes=[Traducao(receitas=[_traduzida(salada), _traduzida(999)])]
    )

    montadas = criar_montador_de_receitas(modelo, abrir_conexao)(
        [sopa, salada, 999], [], USUARIO
    )

    assert [r["id"] for r in montadas] == [salada]


def test_sem_receitas_citadas_nao_chama_o_llm(abrir_conexao):
    modelo = ModeloFalso(decisoes=[])

    assert criar_montador_de_receitas(modelo, abrir_conexao)([], [], USUARIO) == []
    assert modelo.recebido == []


def test_falha_do_llm_devolve_lista_vazia_sem_derrubar_o_turno(
    abrir_conexao, frango, caplog
):
    modelo = ModeloFalso(decisoes=[])

    assert (
        criar_montador_de_receitas(modelo, abrir_conexao)([frango], [], USUARIO) == []
    )
    assert "receitas citadas" in caplog.text
