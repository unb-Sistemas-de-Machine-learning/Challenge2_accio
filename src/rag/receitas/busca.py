import os
import sys
from dataclasses import dataclass

import psycopg
from psycopg.rows import dict_row

from receitas.embeddings import Codificador, carregar_codificador, para_vetor_sql
from receitas.filtros import Filtros, montar_filtros
from receitas.fusao import fundir_rrf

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
    SELECT id, titulo, ner_texto, ingredientes_texto, instrucoes, link,
           culinaria, categoria, tempo_min, kcal, gordura_g, acucar_g,
           carboidrato_g, proteina_g, nutricao_estimada
    FROM receitas WHERE id = ANY(%s)
"""


@dataclass(frozen=True)
class Candidata:
    receita: dict
    pontuacao: float
    posicoes: dict[str, int]


def buscar(
    conexao: psycopg.Connection,
    consulta: str,
    codificar: Codificador,
    filtros: Filtros | None = None,
    limite: int = LIMITE_PADRAO,
) -> list[Candidata]:
    consulta = consulta.strip()
    if not consulta:
        raise ValueError("A consulta não pode ser vazia")
    condicao, parametros = montar_filtros(filtros or Filtros())
    parametros |= {
        "consulta": consulta,
        "vetor": para_vetor_sql(codificar([consulta])[0]),
        "por_lista": CANDIDATOS_POR_LISTA,
    }

    with conexao.transaction():
        for nome, valor in AJUSTES_DA_BUSCA.items():
            conexao.execute("SELECT set_config(%s, %s, true)", (nome, valor))
        listas = {
            nome: [
                id_
                for (id_,) in conexao.execute(sql.format(filtros=condicao), parametros)
            ]
            for nome, sql in LISTAS.items()
        }
        melhores = fundir_rrf(listas)[:limite]
        with conexao.cursor(row_factory=dict_row) as cursor:
            cursor.execute(DETALHES, ([f.id for f in melhores],))
            receitas = {linha["id"]: linha for linha in cursor}

    return [Candidata(receitas[f.id], f.pontuacao, f.posicoes) for f in melhores]


if __name__ == "__main__":
    with psycopg.connect(os.environ["DATABASE_URL"]) as conexao:
        for candidata in buscar(
            conexao, " ".join(sys.argv[1:]), carregar_codificador()
        ):
            print(
                f"{candidata.pontuacao:.4f}  {candidata.receita['titulo']}  "
                f"{candidata.posicoes}"
            )
