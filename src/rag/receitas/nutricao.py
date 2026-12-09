from dataclasses import dataclass

import psycopg
from psycopg.types.json import Jsonb

NUTRIENTES = ("kcal", "proteina_g", "gordura_g", "carboidrato_g", "acucar_g")
XICARAS_POR_UNIDADE = {
    "cup": 1,
    "tablespoon": 1 / 16,
    "teaspoon": 1 / 48,
    "fluid_ounce": 1 / 8,
    "pint": 2,
    "quart": 4,
    "gallon": 16,
    "milliliter": 1 / 240,
    "liter": 1000 / 240,
}
GRAMAS_POR_UNIDADE_DE_MASSA = {
    "gram": 1,
    "kilogram": 1000,
    "ounce": 28.35,
    "pound": 453.6,
    "pinch": 0.36,
    "dash": 0.6,
}
LIMITE_DE_ESTIMATIVA = 0.10
FAIXA_DE_KCAL_POR_PORCAO = (20, 1500)


@dataclass(frozen=True)
class Referencia:
    por_100g: dict[str, float | None]
    estimada: bool
    gramas_por_xicara: float | None
    gramas_por_unidade: float | None


def gramas_do_item(item: dict, referencia: Referencia) -> float | None:
    quantidade, unidade = item.get("quantidade"), item.get("unidade")
    if quantidade is None:
        return None
    if unidade in GRAMAS_POR_UNIDADE_DE_MASSA:
        return quantidade * GRAMAS_POR_UNIDADE_DE_MASSA[unidade]
    if unidade in XICARAS_POR_UNIDADE:
        if referencia.gramas_por_xicara is None:
            return None
        return quantidade * XICARAS_POR_UNIDADE[unidade] * referencia.gramas_por_xicara
    if referencia.gramas_por_unidade is None:
        return None
    return quantidade * referencia.gramas_por_unidade


def nutricao_da_receita(
    ingredientes: list[dict], referencias: dict[str, Referencia]
) -> tuple[dict[str, float], bool]:
    totais = dict.fromkeys(NUTRIENTES, 0.0)
    kcal_estimada = 0.0
    sem_gramas = 0
    for item in ingredientes:
        referencia = referencias.get(item.get("nome") or "")
        if referencia is None:
            continue
        gramas = gramas_do_item(item, referencia)
        if gramas is None:
            sem_gramas += item.get("quantidade") is not None
            continue
        for nutriente in NUTRIENTES:
            totais[nutriente] += gramas / 100 * (referencia.por_100g[nutriente] or 0)
        if referencia.estimada:
            kcal_estimada += gramas / 100 * (referencia.por_100g["kcal"] or 0)
    estimada = sem_gramas > 0 or (
        totais["kcal"] > 0 and kcal_estimada / totais["kcal"] > LIMITE_DE_ESTIMATIVA
    )
    return {n: round(v, 1) for n, v in totais.items()}, estimada


def carregar_referencias(conexao: psycopg.Connection) -> dict[str, Referencia]:
    linhas = conexao.execute(
        """
        SELECT m.nome, m.gramas_por_xicara, m.gramas_por_unidade,
               m.alimento_id IS NULL OR a.kcal_estimada,
               coalesce(a.kcal, m.kcal), coalesce(a.proteina_g, m.proteina_g),
               coalesce(a.gordura_g, m.gordura_g), coalesce(a.carboidrato_g, m.carboidrato_g),
               coalesce(a.acucar_g, m.acucar_g)
        FROM mapa_ingredientes m
        LEFT JOIN alimentos_nutricao a ON a.id = m.alimento_id
        """
    ).fetchall()
    return {
        nome: Referencia(
            por_100g={
                n: float(v) if v is not None else None
                for n, v in zip(NUTRIENTES, valores)
            },
            estimada=estimada,
            gramas_por_xicara=float(xicara) if xicara else None,
            gramas_por_unidade=float(unidade) if unidade else None,
        )
        for nome, xicara, unidade, estimada, *valores in linhas
    }


def calcular_nutricao(conexao: psycopg.Connection) -> dict[str, int]:
    referencias = carregar_referencias(conexao)
    receitas = conexao.execute(
        "SELECT id, ingredientes FROM receitas WHERE ingredientes IS NOT NULL"
    ).fetchall()
    atualizacoes = []
    for receita_id, ingredientes in receitas:
        totais, estimada = nutricao_da_receita(ingredientes, referencias)
        atualizacoes.append(
            {"id": receita_id, "totais": Jsonb(totais), "estimada": estimada}
        )
    minimo, maximo = FAIXA_DE_KCAL_POR_PORCAO
    na_faixa = (
        f"(%(totais)s::jsonb->>'kcal')::numeric / porcoes BETWEEN {minimo} AND {maximo}"
    )
    por_porcao = ", ".join(
        f"{nutriente} = CASE WHEN {na_faixa} THEN round("
        f"(%(totais)s::jsonb->>'{nutriente}')::numeric / porcoes, 1) END"
        for nutriente in NUTRIENTES
    )
    with conexao.transaction(), conexao.cursor() as cursor:
        cursor.executemany(
            f"""
            UPDATE receitas SET nutricao_total = %(totais)s,
                nutricao_estimada = %(estimada)s, {por_porcao}
            WHERE id = %(id)s
            """,
            atualizacoes,
        )
        fora_da_faixa = conexao.execute(
            "SELECT count(*) FROM receitas WHERE porcoes IS NOT NULL AND kcal IS NULL"
        ).fetchone()[0]
    return {
        "receitas": len(atualizacoes),
        "estimadas": sum(1 for a in atualizacoes if a["estimada"]),
        "fora_da_faixa": fora_da_faixa,
    }


if __name__ == "__main__":
    import os

    from receitas.esquema import aplicar_esquema
    from receitas.llm import ClienteLLM
    from receitas.nutricao_llm import estimar_acucar, mapear_ingredientes

    cliente = ClienteLLM.do_ambiente()
    with psycopg.connect(os.environ["DATABASE_URL"]) as conexao:
        aplicar_esquema(conexao)
        print("Açúcar estimado em", estimar_acucar(conexao, cliente), "alimentos")
        print(mapear_ingredientes(conexao, cliente))
        print(calcular_nutricao(conexao))
