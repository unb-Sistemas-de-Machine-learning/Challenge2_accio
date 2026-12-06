import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import psycopg

from receitas.llm import ClienteLLM, RespostaInvalida
from receitas.nutricao_llm import CHAMADAS_EM_PARALELO, em_lotes

CULINARIAS = (
    "american",
    "italian",
    "mexican",
    "asian",
    "brazilian",
    "french",
    "mediterranean",
    "indian",
    "other",
)
CATEGORIAS = ("breakfast", "lunch", "snack", "dinner", "dessert")
LIMITE_DE_MINUTOS = 24 * 60
LIMITE_DE_PORCOES = 50
LIMITE_DAS_INSTRUCOES = 600
LOTE_DE_RECEITAS = 20

SISTEMA = f"""You classify recipes from a US recipe site. Answer only in json.

Each recipe comes with an index "i"; repeat it in the answer. For each recipe give:
- "culinaria": one of {", ".join(CULINARIAS)}. Use "american" for typical US home
  cooking (casseroles, BBQ, cookies, pies). Use "other" when no option fits.
- "categoria": one of {", ".join(CATEGORIAS)}. The main moment of the day the dish is
  eaten; sweets, cakes and pies are "dessert"; dips, drinks and appetizers are "snack";
  main dishes default to "dinner".
- "tempo_min": time in minutes to prepare and cook (including baking and slow
  cooking), as an integer. Do not count waiting time such as chilling, refrigerating,
  freezing, marinating, resting, soaking or letting dough rise.
- "porcoes": number of servings the recipe yields, as an integer. When not stated,
  estimate from the quantities (e.g. a 9x13 pan of lasagna serves 8, a batch of
  cookies serves the number of cookies divided by 2).

EXAMPLE JSON OUTPUT:
{{"receitas": [{{"i": 0, "culinaria": "italian", "categoria": "dinner",
"tempo_min": 45, "porcoes": 6}}]}}"""

INSERIR = """
    INSERT INTO classificacao_receitas (hash, culinaria, categoria, tempo_min, porcoes,
                                        modelo)
    VALUES (%(hash)s, %(culinaria)s, %(categoria)s, %(tempo_min)s, %(porcoes)s,
            %(modelo)s)
    ON CONFLICT (hash) DO NOTHING
"""

APLICAR = """
    UPDATE receitas r
    SET culinaria = c.culinaria, categoria = c.categoria,
        tempo_min = c.tempo_min, porcoes = c.porcoes
    FROM classificacao_receitas c
    WHERE c.hash = r.hash
      AND (r.culinaria, r.categoria, r.tempo_min, r.porcoes)
          IS DISTINCT FROM (c.culinaria, c.categoria, c.tempo_min, c.porcoes)
"""


@dataclass
class RelatorioClassificacao:
    pedidas: int = 0
    classificadas: int = 0
    sem_resposta: int = 0
    aplicadas: int = 0


def inteiro_no_intervalo(valor, limite: int) -> int | None:
    if isinstance(valor, bool) or not isinstance(valor, int | float):
        return None
    return round(valor) if 1 <= valor <= limite else None


def valor_da_lista(valor, opcoes: tuple[str, ...]) -> str | None:
    if not isinstance(valor, str):
        return None
    valor = valor.strip().lower()
    return valor if valor in opcoes else None


def interpretar_classificacao(resposta: dict, hashes: list[str]) -> list[dict]:
    linhas = {}
    for item in resposta.get("receitas") or []:
        indice = item.get("i") if isinstance(item, dict) else None
        if isinstance(indice, bool) or not isinstance(indice, int):
            continue
        if not 0 <= indice < len(hashes):
            continue
        linha = {
            "hash": hashes[indice],
            "culinaria": valor_da_lista(item.get("culinaria"), CULINARIAS),
            "categoria": valor_da_lista(item.get("categoria"), CATEGORIAS),
            "tempo_min": inteiro_no_intervalo(item.get("tempo_min"), LIMITE_DE_MINUTOS),
            "porcoes": inteiro_no_intervalo(item.get("porcoes"), LIMITE_DE_PORCOES),
        }
        if any(linha[campo] is not None for campo in linha if campo != "hash"):
            linhas[linha["hash"]] = linha
    return list(linhas.values())


def receitas_pendentes(conexao: psycopg.Connection) -> list[dict]:
    colunas = ("hash", "titulo", "ingredientes", "instrucoes")
    linhas = conexao.execute(
        """
        SELECT r.hash, r.titulo, r.ner_texto, left(r.instrucoes, %s)
        FROM receitas r
        WHERE NOT EXISTS (SELECT 1 FROM classificacao_receitas c WHERE c.hash = r.hash)
        ORDER BY r.id
        """,
        (LIMITE_DAS_INSTRUCOES,),
    ).fetchall()
    return [dict(zip(colunas, linha, strict=True)) for linha in linhas]


def classificar_receitas(
    conexao: psycopg.Connection, cliente: ClienteLLM, limite: int | None = None
) -> RelatorioClassificacao:
    pendentes = receitas_pendentes(conexao)[:limite]
    relatorio = RelatorioClassificacao(pedidas=len(pendentes))

    def classificar_lote(lote: list[dict]) -> list[dict]:
        pedido = [
            {"i": i} | {campo: receita[campo] for campo in receita if campo != "hash"}
            for i, receita in enumerate(lote)
        ]
        try:
            resposta = cliente.pedir_json(SISTEMA, json.dumps({"receitas": pedido}))
        except RespostaInvalida:
            return []
        return interpretar_classificacao(resposta, [r["hash"] for r in lote])

    with ThreadPoolExecutor(CHAMADAS_EM_PARALELO) as executor:
        lotes = em_lotes(pendentes, LOTE_DE_RECEITAS)
        for linhas in executor.map(classificar_lote, lotes):
            linhas = [linha | {"modelo": cliente.modelo} for linha in linhas]
            with conexao.transaction(), conexao.cursor() as cursor:
                cursor.executemany(INSERIR, linhas)
            relatorio.classificadas += len(linhas)
    relatorio.sem_resposta = relatorio.pedidas - relatorio.classificadas
    relatorio.aplicadas = aplicar_classificacao(conexao)
    return relatorio


def aplicar_classificacao(conexao: psycopg.Connection) -> int:
    with conexao.transaction():
        return conexao.execute(APLICAR).rowcount


if __name__ == "__main__":
    import os
    import sys

    from receitas.esquema import aplicar_esquema
    from receitas.nutricao import calcular_nutricao

    limite = int(sys.argv[1]) if sys.argv[1:] else None
    with psycopg.connect(os.environ["DATABASE_URL"]) as conexao:
        aplicar_esquema(conexao)
        print(classificar_receitas(conexao, ClienteLLM.do_ambiente(), limite))
        print(calcular_nutricao(conexao))
