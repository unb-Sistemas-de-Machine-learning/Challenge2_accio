import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import psycopg

from receitas.llm import ClienteLLM, RespostaInvalida

NUTRIENTES = ("kcal", "proteina_g", "gordura_g", "carboidrato_g", "acucar_g")
LIMITES_POR_100G = {"kcal": 900} | {n: 100 for n in NUTRIENTES[1:]}
LIMITE_DE_GRAMAS = 5000
LOTE_DE_INGREDIENTES = 40
LOTE_DE_ALIMENTOS = 60
CHAMADAS_EM_PARALELO = 8

SISTEMA_MAPA = """You map recipe ingredient names (English, US recipes) to foods of the
Brazilian food composition table TACO. Answer only in json.

TACO foods, one per line as id|name (Portuguese):
{alimentos}

Names may contain quantities, brands or notes: consider only the main ingredient.

Each ingredient comes with an index "i"; repeat it in the answer.

For each ingredient give:
- "taco_id": id of the TACO food that is the same ingredient (prefer the raw form when the
  table has no processed version, e.g. canned diced tomatoes -> raw tomato). Never pick a
  different food just because it shares the packaging or preparation. null if the table
  has no food of the same kind.
- "gramas_por_xicara": weight in grams of 1 US cup (240 ml) of the ingredient; null if it
  is never measured by volume.
- "gramas_por_unidade": weight in grams of one unit as counted in recipes (1 egg, 1 clove,
  1 slice, 1 can, 1 package); null if it is never counted.
- "por_100g": only when taco_id is null, your estimate per 100 g with keys kcal,
  proteina_g, gordura_g, carboidrato_g, acucar_g; otherwise null.

EXAMPLE JSON OUTPUT:
{{"itens": [{{"i": 0, "taco_id": 488, "gramas_por_xicara": 243,
"gramas_por_unidade": 50, "por_100g": null}}]}}"""

SISTEMA_ACUCAR = """You estimate nutrients per 100 g of foods from the Brazilian table
TACO. Answer only in json. For each food give "acucar_g" (total sugars). When a food lists
other keys as missing, also estimate them (kcal, proteina_g, gordura_g, carboidrato_g).

EXAMPLE JSON OUTPUT:
{"alimentos": [{"id": 1, "acucar_g": 0.3}, {"id": 2, "acucar_g": 4.7, "kcal": 61}]}"""

INSERIR_MAPA = """
    INSERT INTO mapa_ingredientes (nome, alimento_id, gramas_por_xicara, gramas_por_unidade,
                                   kcal, proteina_g, gordura_g, carboidrato_g, acucar_g,
                                   modelo)
    VALUES (%(nome)s, %(alimento_id)s, %(gramas_por_xicara)s, %(gramas_por_unidade)s,
            %(kcal)s, %(proteina_g)s, %(gordura_g)s, %(carboidrato_g)s, %(acucar_g)s,
            %(modelo)s)
    ON CONFLICT (nome) DO NOTHING
"""


@dataclass
class RelatorioMapa:
    pedidos: int = 0
    mapeados: int = 0
    sem_correspondencia: int = 0
    sem_resposta: int = 0


def em_lotes(itens: list, tamanho: int) -> list[list]:
    return [itens[i : i + tamanho] for i in range(0, len(itens), tamanho)]


def numero_plausivel(valor, limite: float) -> float | None:
    if isinstance(valor, bool) or not isinstance(valor, int | float):
        return None
    return float(valor) if 0 <= valor <= limite else None


def interpretar_mapa(
    resposta: dict, nomes: list[str], ids_validos: set[int]
) -> list[dict]:
    linhas = {}
    for item in resposta.get("itens") or []:
        indice = item.get("i") if isinstance(item, dict) else None
        if isinstance(indice, bool) or not isinstance(indice, int):
            continue
        if not 0 <= indice < len(nomes):
            continue
        nome = nomes[indice]
        alimento_id = item.get("taco_id")
        if alimento_id not in ids_validos:
            alimento_id = None
        estimativa = item.get("por_100g") if alimento_id is None else None
        estimativa = estimativa if isinstance(estimativa, dict) else {}
        linhas[nome] = {
            "nome": nome,
            "alimento_id": alimento_id,
            "gramas_por_xicara": numero_plausivel(
                item.get("gramas_por_xicara"), LIMITE_DE_GRAMAS
            )
            or None,
            "gramas_por_unidade": numero_plausivel(
                item.get("gramas_por_unidade"), LIMITE_DE_GRAMAS
            )
            or None,
        } | {
            n: numero_plausivel(estimativa.get(n), LIMITES_POR_100G[n])
            for n in NUTRIENTES
        }
    return list(linhas.values())


def interpretar_acucar(resposta: dict, ids_validos: set[int]) -> list[dict]:
    linhas = []
    for item in resposta.get("alimentos") or []:
        if not isinstance(item, dict) or item.get("id") not in ids_validos:
            continue
        valores = {
            n: numero_plausivel(item.get(n), LIMITES_POR_100G[n]) for n in NUTRIENTES
        }
        if valores["acucar_g"] is not None:
            linhas.append({"id": item["id"]} | valores)
    return linhas


def nomes_pendentes(conexao: psycopg.Connection) -> list[str]:
    return [
        nome
        for (nome,) in conexao.execute(
            """
            SELECT DISTINCT item->>'nome'
            FROM receitas, jsonb_array_elements(ingredientes) AS item
            WHERE item->>'nome' ~ '[a-z]'
              AND NOT EXISTS (SELECT 1 FROM mapa_ingredientes m
                              WHERE m.nome = item->>'nome')
            ORDER BY 1
            """
        )
    ]


def lista_de_alimentos(conexao: psycopg.Connection) -> tuple[str, set[int]]:
    alimentos = conexao.execute(
        "SELECT id, nome FROM alimentos_nutricao ORDER BY id"
    ).fetchall()
    return "\n".join(f"{i}|{nome}" for i, nome in alimentos), {i for i, _ in alimentos}


def mapear_ingredientes(
    conexao: psycopg.Connection, cliente: ClienteLLM, limite: int | None = None
) -> RelatorioMapa:
    texto_dos_alimentos, ids_validos = lista_de_alimentos(conexao)
    sistema = SISTEMA_MAPA.format(alimentos=texto_dos_alimentos)
    nomes = nomes_pendentes(conexao)[:limite]
    relatorio = RelatorioMapa(pedidos=len(nomes))

    def mapear_lote(lote: list[str]) -> list[dict]:
        try:
            resposta = cliente.pedir_json(
                sistema,
                json.dumps(
                    {"ingredientes": [{"i": i, "nome": n} for i, n in enumerate(lote)]}
                ),
            )
        except RespostaInvalida:
            return []
        return interpretar_mapa(resposta, lote, ids_validos)

    with ThreadPoolExecutor(CHAMADAS_EM_PARALELO) as executor:
        for linhas in executor.map(mapear_lote, em_lotes(nomes, LOTE_DE_INGREDIENTES)):
            linhas = [linha | {"modelo": cliente.modelo} for linha in linhas]
            with conexao.transaction(), conexao.cursor() as cursor:
                cursor.executemany(INSERIR_MAPA, linhas)
            relatorio.mapeados += sum(1 for linha in linhas if linha["alimento_id"])
            relatorio.sem_correspondencia += sum(
                1 for linha in linhas if not linha["alimento_id"]
            )
    relatorio.sem_resposta = (
        relatorio.pedidos - relatorio.mapeados - relatorio.sem_correspondencia
    )
    return relatorio


def estimar_acucar(conexao: psycopg.Connection, cliente: ClienteLLM) -> int:
    alimentos = conexao.execute(
        f"SELECT id, nome, {', '.join(NUTRIENTES[:-1])} FROM alimentos_nutricao"
        " WHERE acucar_g IS NULL ORDER BY id"
    ).fetchall()
    ids_validos = {linha[0] for linha in alimentos}
    pedidos = [
        {"id": linha[0], "nome": linha[1]}
        | {
            "faltando": [n for n, v in zip(NUTRIENTES[:-1], linha[2:]) if v is None]
            or None
        }
        for linha in alimentos
    ]

    def estimar_lote(lote: list[dict]) -> list[dict]:
        try:
            resposta = cliente.pedir_json(
                SISTEMA_ACUCAR, json.dumps({"alimentos": lote})
            )
        except RespostaInvalida:
            return []
        return interpretar_acucar(resposta, ids_validos)

    gravados = 0
    with ThreadPoolExecutor(CHAMADAS_EM_PARALELO) as executor:
        for linhas in executor.map(estimar_lote, em_lotes(pedidos, LOTE_DE_ALIMENTOS)):
            with conexao.transaction(), conexao.cursor() as cursor:
                cursor.executemany(
                    """
                    UPDATE alimentos_nutricao SET
                        acucar_g = %(acucar_g)s,
                        nutrientes_estimados = nutrientes_estimados
                            OR (kcal IS NULL AND %(kcal)s::numeric IS NOT NULL)
                            OR (proteina_g IS NULL AND %(proteina_g)s::numeric IS NOT NULL)
                            OR (gordura_g IS NULL AND %(gordura_g)s::numeric IS NOT NULL)
                            OR (carboidrato_g IS NULL AND %(carboidrato_g)s::numeric IS NOT NULL),
                        kcal = coalesce(kcal, %(kcal)s::numeric),
                        proteina_g = coalesce(proteina_g, %(proteina_g)s::numeric),
                        gordura_g = coalesce(gordura_g, %(gordura_g)s::numeric),
                        carboidrato_g = coalesce(carboidrato_g, %(carboidrato_g)s::numeric)
                    WHERE id = %(id)s
                    """,
                    linhas,
                )
            gravados += len(linhas)
    return gravados
