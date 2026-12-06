import pytest

from receitas.enriquecimento import (
    QualidadeInsuficiente,
    marcar_enriquecidas,
    problemas,
    verificar,
)
from receitas.esquema import aplicar_esquema


def contagens(**campos):
    return {
        "receitas": 100,
        "sem_nutricao": 0,
        "sem_classificacao": 0,
        "sem_embedding": 0,
        "com_kcal_por_porcao": 95,
        "kcal_fora_da_faixa": 0,
        "pendentes": 0,
    } | campos


def test_sem_problemas_quando_tudo_preenchido():
    assert problemas(contagens()) == []


def test_aponta_campos_vazios_e_valores_fora_da_faixa():
    encontrados = problemas(
        contagens(sem_nutricao=2, sem_embedding=1, kcal_fora_da_faixa=3)
    )

    assert encontrados == [
        "2 receitas sem nutrição total",
        "1 receitas sem embedding",
        "3 receitas com kcal por porção fora da faixa",
    ]


def test_tolera_pouca_classificacao_faltando_mas_nao_muita():
    assert problemas(contagens(sem_classificacao=1)) == []
    assert problemas(contagens(sem_classificacao=2)) == [
        "2 receitas sem classificação completa"
    ]


def test_exige_kcal_por_porcao_na_maioria():
    assert problemas(contagens(com_kcal_por_porcao=89)) == [
        "só 89 de 100 receitas com kcal por porção"
    ]


def test_banco_vazio_e_problema():
    assert problemas(contagens(receitas=0)) == ["nenhuma receita no banco"]


def inserir(conexao, letra, embedding, kcal):
    conexao.execute(
        "INSERT INTO receitas (hash, uid_origem, fonte, titulo, ingredientes_texto,"
        " ner_texto, instrucoes, nutricao_total, culinaria, categoria, tempo_min,"
        " porcoes, kcal, embedding) VALUES (repeat(%s, 64), 'u', '', 't', 'x', '',"
        " 'x', '{}', 'italian', 'dinner', 30, 4, %s, %s)",
        (letra, kcal, embedding),
    )


def test_verifica_e_marca_so_as_completas(conexao):
    aplicar_esquema(conexao)
    vetor = "[" + ",".join(["0.1"] * 384) + "]"
    inserir(conexao, "a", vetor, 300)
    inserir(conexao, "b", None, 300)

    with pytest.raises(QualidadeInsuficiente, match="1 receitas sem embedding"):
        verificar(conexao)
    assert marcar_enriquecidas(conexao) == 1
    assert marcar_enriquecidas(conexao) == 0
