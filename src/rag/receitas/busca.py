import argparse
import os
from collections.abc import Sequence
from dataclasses import dataclass

import psycopg
from psycopg.rows import dict_row

from receitas.embeddings import Codificador, carregar_codificador, para_vetor_sql
from receitas.filtros import Filtros, montar_filtros
from receitas.fusao import fundir_rrf
from receitas.rerank import (
    LIMITE_REORDENADO,
    Reordenador,
    carregar_reordenador,
    ranquear,
    texto_para_rerank,
)

CANDIDATOS_POR_LISTA = 50
LIMITE_PADRAO = 20
LIMITE_DE_SIMILARIDADE_DO_TITULO = 0.5
AJUSTES_DA_BUSCA = {
    "hnsw.ef_search": "100",
    "hnsw.iterative_scan": "relaxed_order",
    "pg_trgm.word_similarity_threshold": str(LIMITE_DE_SIMILARIDADE_DO_TITULO),
}

LEXICAL = """
    WITH q AS (
        SELECT replace(
            plainto_tsquery('english', %(consulta)s)::text, '&', '|'
        )::tsquery AS termos
    )
    SELECT id FROM receitas, q
    WHERE tsv @@ q.termos AND {filtros}
    ORDER BY ts_rank_cd(tsv, q.termos) DESC, id
    LIMIT %(por_lista)s
"""
TRIGRAMA = """
    SELECT id FROM receitas
    WHERE %(consulta)s <%% titulo AND {filtros}
    ORDER BY word_similarity(%(consulta)s, titulo) DESC, id
    LIMIT %(por_lista)s
"""
VETORIAL = """
    WITH proximas AS MATERIALIZED (
        SELECT id, embedding <=> %(vetor)s::vector AS distancia
        FROM receitas
        WHERE embedding IS NOT NULL AND {filtros}
        ORDER BY embedding <=> %(vetor)s::vector
        LIMIT %(por_lista)s
    )
    SELECT id FROM proximas ORDER BY distancia + 0, id
"""
LISTAS = {"lexical": LEXICAL, "trigrama": TRIGRAMA, "vetorial": VETORIAL}

DETALHES = """
    SELECT id, hash, titulo, ner_texto, ingredientes_texto, instrucoes, link,
           culinaria, categoria, tempo_min, kcal, gordura_g, acucar_g,
           carboidrato_g, proteina_g, nutricao_estimada
    FROM receitas WHERE id = ANY(%s)
"""


@dataclass(frozen=True)
class Candidata:
    receita: dict
    pontuacao: float
    posicoes: dict[str, int]


def _resolver_listas(listas: Sequence[str] | None) -> list[str]:
    if listas is None:
        return list(LISTAS)
    nomes = list(dict.fromkeys(listas))
    if not nomes:
        raise ValueError("Informe ao menos uma lista de busca")
    desconhecidas = [nome for nome in nomes if nome not in LISTAS]
    if desconhecidas:
        raise ValueError(f"Listas desconhecidas: {', '.join(desconhecidas)}")
    return nomes


def buscar(
    conexao: psycopg.Connection,
    consulta: str,
    codificar: Codificador,
    filtros: Filtros | None = None,
    limite: int | None = None,
    reordenar: Reordenador | None = None,
    candidatos_rerank: int = LIMITE_PADRAO,
    listas: Sequence[str] | None = None,
) -> list[Candidata]:
    consulta = consulta.strip()
    if not consulta:
        raise ValueError("A consulta não pode ser vazia")
    nomes_das_listas = _resolver_listas(listas)
    limite_final = (
        limite
        if limite is not None
        else (LIMITE_REORDENADO if reordenar is not None else LIMITE_PADRAO)
    )
    if limite_final < 0:
        raise ValueError("O limite não pode ser negativo")
    if limite_final == 0:
        return []
    limite_rrf = (
        max(candidatos_rerank, limite_final) if reordenar is not None else limite_final
    )

    condicao, parametros = montar_filtros(filtros or Filtros())
    parametros |= {
        "consulta": consulta,
        "por_lista": CANDIDATOS_POR_LISTA,
    }
    if "vetorial" in nomes_das_listas:
        parametros["vetor"] = para_vetor_sql(codificar([consulta])[0])

    with conexao.transaction():
        for nome, valor in AJUSTES_DA_BUSCA.items():
            conexao.execute("SELECT set_config(%s, %s, true)", (nome, valor))
        resultados = {
            nome: [
                id_
                for (id_,) in conexao.execute(
                    LISTAS[nome].format(filtros=condicao), parametros
                )
            ]
            for nome in nomes_das_listas
        }
        melhores = fundir_rrf(resultados)[:limite_rrf]
        with conexao.cursor(row_factory=dict_row) as cursor:
            cursor.execute(DETALHES, ([f.id for f in melhores],))
            receitas = {linha["id"]: linha for linha in cursor}

    if reordenar is None:
        return [Candidata(receitas[f.id], f.pontuacao, f.posicoes) for f in melhores]

    posicoes_por_id = {
        f.id: {**f.posicoes, "rrf": posicao}
        for posicao, f in enumerate(melhores, start=1)
    }
    itens = [
        (
            f.id,
            texto_para_rerank(receitas[f.id]["titulo"], receitas[f.id]["ner_texto"]),
        )
        for f in melhores
    ]
    reordenadas = ranquear(consulta, itens, reordenar, limite=limite_final)
    return [
        Candidata(receitas[id_], pontuacao, posicoes_por_id[id_])
        for id_, pontuacao in reordenadas
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Busca receitas no banco.")
    parser.add_argument("consulta", nargs="+")
    parser.add_argument("--rerank", action="store_true")
    parser.add_argument("--limite", type=int, default=None)
    argumentos = parser.parse_args()

    reordenador = carregar_reordenador() if argumentos.rerank else None
    with psycopg.connect(os.environ["DATABASE_URL"]) as conexao:
        for candidata in buscar(
            conexao,
            " ".join(argumentos.consulta),
            carregar_codificador(),
            limite=argumentos.limite,
            reordenar=reordenador,
        ):
            print(
                f"{candidata.pontuacao:.4f}  {candidata.receita['titulo']}  "
                f"{candidata.posicoes}"
            )
