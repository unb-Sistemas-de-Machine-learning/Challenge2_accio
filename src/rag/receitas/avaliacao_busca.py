import argparse
import json
import os
import time
from collections.abc import Collection, Sequence
from datetime import date
from pathlib import Path
from statistics import mean

import psycopg

from receitas import rerank
from receitas.busca import buscar
from receitas.embeddings import MODELO as MODELO_DE_EMBEDDINGS
from receitas.embeddings import Codificador, carregar_codificador

PASTA = Path(__file__).resolve().parents[1] / "avaliacao"
CONSULTAS = PASTA / "consultas.json"
RESULTADOS = PASTA / "resultados_busca.json"
PROFUNDIDADE = 10
CONFIGURACOES = {
    "vetorial": {"listas": ["vetorial"], "com_rerank": False},
    "híbrida": {"listas": None, "com_rerank": False},
    "híbrida + re-rank": {"listas": None, "com_rerank": True},
}
METRICAS = ("recall@5", "recall@10", "mrr@10", "nao_julgadas@10", "ms")


def recall(ordem: Sequence[str], relevantes: Collection[str], k: int) -> float:
    """Dividido por min(k, relevantes): pergunta se o top k está cheio de relevantes."""
    if not relevantes:
        return 0.0
    return len(set(ordem[:k]) & set(relevantes)) / min(k, len(relevantes))


def mrr(ordem: Sequence[str], relevantes: Collection[str], k: int) -> float:
    for posicao, item in enumerate(ordem[:k], start=1):
        if item in relevantes:
            return 1 / posicao
    return 0.0


def medir(
    ordem: Sequence[str],
    relevantes: Collection[str],
    julgadas: Collection[str],
) -> dict[str, float]:
    topo = ordem[:PROFUNDIDADE]
    return {
        "recall@5": recall(ordem, relevantes, 5),
        "recall@10": recall(ordem, relevantes, 10),
        "mrr@10": mrr(ordem, relevantes, 10),
        "nao_julgadas@10": sum(i not in julgadas for i in topo) / len(topo)
        if topo
        else 0.0,
    }


def media(linhas: list[dict]) -> dict[str, float]:
    return {nome: round(mean(linha[nome] for linha in linhas), 3) for nome in METRICAS}


def avaliar(
    conexao: psycopg.Connection,
    consultas: list[dict],
    codificar: Codificador,
    reordenar: rerank.Reordenador,
    idioma: str = "en",
    a_julgar: dict | None = None,
) -> dict[str, list[dict]]:
    marcadas = [r["hash"] for c in consultas for r in c["relevantes"]]
    no_banco = {
        h
        for (h,) in conexao.execute(
            "SELECT hash FROM receitas WHERE hash = ANY(%s)", (marcadas,)
        )
    }
    por_configuracao: dict[str, list[dict]] = {}
    escolhidas = [c for c in consultas if c[idioma]]
    for nome, opcoes in CONFIGURACOES.items():
        argumentos = {
            "listas": opcoes["listas"],
            "limite": PROFUNDIDADE,
            "reordenar": reordenar if opcoes["com_rerank"] else None,
        }
        buscar(conexao, escolhidas[0][idioma], codificar, **argumentos)
        linhas = por_configuracao[nome] = []
        for consulta in escolhidas:
            inicio = time.perf_counter()
            candidatas = buscar(conexao, consulta[idioma], codificar, **argumentos)
            milissegundos = (time.perf_counter() - inicio) * 1000
            relevantes = {r["hash"] for r in consulta["relevantes"]} & no_banco
            julgadas = {
                r["hash"]
                for r in consulta["relevantes"] + consulta["julgados_nao_relevantes"]
            }
            ordem = [c.receita["hash"] for c in candidatas]
            if a_julgar is not None:
                for candidata in candidatas:
                    receita = candidata.receita
                    if receita["hash"] not in julgadas:
                        a_julgar[consulta["id"], receita["hash"]] = {
                            "consulta": consulta["id"],
                            "hash": receita["hash"],
                            "titulo": receita.get("titulo"),
                            "ingredientes": receita.get("ner_texto"),
                        }
            linhas.append(
                {
                    "id": consulta["id"],
                    "tema": consulta["tema"],
                    "ms": milissegundos,
                    **medir(ordem, relevantes, julgadas),
                }
            )
    return por_configuracao


def tabela(resumo: dict[str, dict]) -> str:
    cabecalho = (
        "| Configuração | Recall@5 | Recall@10 | MRR@10 | Não julgadas | Tempo (ms) |"
    )
    linhas = [cabecalho, "|---|---|---|---|---|---|"]
    for nome, m in resumo.items():
        linhas.append(
            f"| {nome} | {m['recall@5']:.3f} | {m['recall@10']:.3f} | "
            f"{m['mrr@10']:.3f} | {m['nao_julgadas@10']:.0%} | {m['ms']:.0f} |"
        )
    return "\n".join(linhas)


def main(argumentos: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Recall@k e MRR da busca de receitas.")
    parser.add_argument("--saida", type=Path, default=RESULTADOS)
    parametros = parser.parse_args(argumentos)

    consultas = json.loads(CONSULTAS.read_text(encoding="utf-8"))["consultas"]
    codificar = carregar_codificador()
    reordenar = rerank.carregar_reordenador()
    marcadas = {r["hash"] for c in consultas for r in c["relevantes"]}
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as conexao:
        total = conexao.execute("SELECT count(*) FROM receitas").fetchone()[0]
        presentes = conexao.execute(
            "SELECT count(*) FROM receitas WHERE hash = ANY(%s)", (list(marcadas),)
        ).fetchone()[0]
        a_julgar: dict = {}
        medidas = {
            "en": avaliar(
                conexao, consultas, codificar, reordenar, "en", a_julgar=a_julgar
            ),
            "pt": avaliar(conexao, consultas, codificar, reordenar, "pt"),
        }

    relatorio = {
        "data": date.today().isoformat(),
        "receitas_no_banco": total,
        "relevantes_marcadas": len(marcadas),
        "relevantes_no_banco": presentes,
        "modelo_de_embeddings": MODELO_DE_EMBEDDINGS,
        "modelo_de_rerank": rerank.MODELO,
        "resumo": {
            idioma: {nome: media(linhas) for nome, linhas in por_nome.items()}
            for idioma, por_nome in medidas.items()
        },
        "por_consulta": medidas["en"],
        "a_julgar": list(a_julgar.values()),
    }
    parametros.saida.write_text(
        json.dumps(relatorio, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    print(f"{total} receitas; {presentes} de {len(marcadas)} relevantes no banco")
    for idioma, resumo in relatorio["resumo"].items():
        print(f"\nConsultas em {idioma}\n{tabela(resumo)}")
    print(f"\n{len(a_julgar)} receitas retornadas ainda sem julgamento")


if __name__ == "__main__":
    main()
