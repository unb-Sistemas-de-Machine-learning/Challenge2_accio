import argparse
import os
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import psycopg

from receitas.baixar import DESTINO
from receitas.carga import ler_csv
from receitas.limpeza import FONTE, calcular_hash, preparar_receita

FORA_DO_ARQUIVO = "nao_esta_no_arquivo"


@dataclass(frozen=True)
class Obsoleta:
    id: int
    titulo: str
    motivo: str


def classificar_arquivo(linhas: Iterable[dict[str, str]]) -> tuple[set, dict]:
    atuais: set[str] = set()
    motivos: dict[str, str] = {}
    for linha in linhas:
        receita, motivo = preparar_receita(linha)
        if receita:
            atuais.add(receita["hash"])
        else:
            motivos[calcular_hash(linha["name"], linha["ingredients"])] = motivo
    if not atuais:
        raise ValueError("O arquivo não tem nenhuma receita válida; nada foi feito")
    return atuais, motivos


def listar_obsoletas(
    conexao: psycopg.Connection, linhas: Iterable[dict[str, str]]
) -> list[Obsoleta]:
    atuais, motivos = classificar_arquivo(linhas)
    no_banco = conexao.execute(
        "SELECT id, titulo, hash FROM receitas WHERE fonte = %s ORDER BY id", (FONTE,)
    ).fetchall()
    return [
        Obsoleta(id_, titulo, motivos.get(hash_, FORA_DO_ARQUIVO))
        for id_, titulo, hash_ in no_banco
        if hash_ not in atuais
    ]


def apagar_obsoletas(
    conexao: psycopg.Connection, linhas: Iterable[dict[str, str]], esperadas: int
) -> int:
    with conexao.transaction():
        conexao.execute("LOCK TABLE receitas IN SHARE ROW EXCLUSIVE MODE")
        obsoletas = listar_obsoletas(conexao, linhas)
        if len(obsoletas) != esperadas:
            raise ValueError(
                f"Há {len(obsoletas)} linhas obsoletas, e não {esperadas}; "
                "nada foi apagado"
            )
        conexao.execute(
            "DELETE FROM receitas WHERE id = ANY(%s)", ([o.id for o in obsoletas],)
        )
    return len(obsoletas)


def main(argumentos: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Lista as receitas do banco que a carga atual não incluiria."
    )
    parser.add_argument("--arquivo", type=Path, default=DESTINO / "all_data.csv")
    parser.add_argument(
        "--apagar",
        type=int,
        metavar="QUANTIDADE",
        help="apaga as listadas, só se forem exatamente esta quantidade",
    )
    opcoes = parser.parse_args(argumentos)
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as conexao:
        obsoletas = listar_obsoletas(conexao, ler_csv(opcoes.arquivo))
        for obsoleta in obsoletas:
            print(f"{obsoleta.id}\t{obsoleta.motivo}\t{obsoleta.titulo}")
        print(f"obsoletas: {len(obsoletas)}")
        if opcoes.apagar is not None:
            try:
                apagadas = apagar_obsoletas(
                    conexao, ler_csv(opcoes.arquivo), opcoes.apagar
                )
            except ValueError as erro:
                raise SystemExit(str(erro)) from erro
            print(f"apagadas: {apagadas}")


if __name__ == "__main__":
    main()
