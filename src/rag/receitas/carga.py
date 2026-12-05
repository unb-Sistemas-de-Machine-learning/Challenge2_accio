import csv
import os
import sys
from collections import Counter
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

from receitas.baixar import DESTINO
from receitas.esquema import aplicar_esquema
from receitas.ingredientes import padronizar_ingredientes
from receitas.limpeza import preparar_receita

DUPLICADA = "duplicada"
COLUNAS = (
    "hash",
    "uid_origem",
    "fonte",
    "link",
    "titulo",
    "descricao",
    "ingredientes_texto",
    "ner_texto",
    "instrucoes",
    "ingredientes",
)
ATUALIZAVEIS = COLUNAS[1:]

UPSERT = f"""
    INSERT INTO receitas ({", ".join(COLUNAS)})
    VALUES ({", ".join(f"%({coluna})s" for coluna in COLUNAS)})
    ON CONFLICT (hash) DO UPDATE
    SET {", ".join(f"{c} = EXCLUDED.{c}" for c in ATUALIZAVEIS)},
        enriquecido_em = NULL
    WHERE ({", ".join(f"receitas.{c}" for c in ATUALIZAVEIS)})
        IS DISTINCT FROM ({", ".join(f"EXCLUDED.{c}" for c in ATUALIZAVEIS)})
"""


@dataclass
class Relatorio:
    lidas: int = 0
    descartadas: Counter = field(default_factory=Counter)
    inseridas: int = 0
    atualizadas: int = 0
    inalteradas: int = 0
    total_no_banco: int = 0

    def __str__(self) -> str:
        linhas = [f"lidas: {self.lidas}"]
        linhas.append(f"descartadas: {sum(self.descartadas.values())}")
        linhas += [f"  {motivo}: {n}" for motivo, n in sorted(self.descartadas.items())]
        for nome in ("inseridas", "atualizadas", "inalteradas", "total_no_banco"):
            linhas.append(f"{nome}: {getattr(self, nome)}")
        return "\n".join(linhas)

    def resumo(self) -> dict:
        return asdict(self) | {"descartadas": dict(self.descartadas)}


def ler_csv(caminho: Path) -> Iterable[dict[str, str]]:
    csv.field_size_limit(10**7)
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        yield from csv.DictReader(arquivo, delimiter="\t", quotechar='"')


def com_ingredientes_padronizados(receita: dict) -> dict:
    itens = padronizar_ingredientes(receita["ingredientes_texto"], receita["ner_texto"])
    return receita | {"ingredientes": Jsonb(itens)}


def preparar_lote(linhas: Iterable[dict[str, str]]) -> tuple[list[dict], Relatorio]:
    relatorio = Relatorio()
    receitas: dict[str, dict] = {}
    for linha in linhas:
        relatorio.lidas += 1
        receita, motivo = preparar_receita(linha)
        if receita and receita["hash"] in receitas:
            motivo = DUPLICADA
        if motivo:
            relatorio.descartadas[motivo] += 1
        else:
            receitas[receita["hash"]] = com_ingredientes_padronizados(receita)
    return list(receitas.values()), relatorio


def contar(conexao: psycopg.Connection) -> int:
    return conexao.execute("SELECT count(*) FROM receitas").fetchone()[0]


def carregar(conexao: psycopg.Connection, linhas: Iterable[dict]) -> Relatorio:
    receitas, relatorio = preparar_lote(linhas)
    with conexao.transaction(), conexao.cursor() as cursor:
        conexao.execute("LOCK TABLE receitas IN SHARE ROW EXCLUSIVE MODE")
        antes = contar(conexao)
        cursor.executemany(UPSERT, receitas)
        gravadas = max(cursor.rowcount, 0)
        relatorio.total_no_banco = contar(conexao)
    relatorio.inseridas = relatorio.total_no_banco - antes
    relatorio.atualizadas = gravadas - relatorio.inseridas
    relatorio.inalteradas = len(receitas) - gravadas
    return relatorio


if __name__ == "__main__":
    caminho = Path(sys.argv[1]) if len(sys.argv) > 1 else DESTINO / "all_data.csv"
    with psycopg.connect(os.environ["DATABASE_URL"]) as conexao:
        aplicar_esquema(conexao)
        print(carregar(conexao, ler_csv(caminho)))
