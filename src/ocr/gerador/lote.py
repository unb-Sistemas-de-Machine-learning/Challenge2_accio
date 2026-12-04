import argparse
import hashlib
import json
import os
import random
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from functools import cache, partial
from pathlib import Path

from gerador.catalogo import carregar_catalogo
from gerador.conteudo import gerar_nota
from gerador.cupom import Layout, compor_cupom
from gerador.degradacao import degradar
from gerador.desenho import desenhar_cupom
from gerador.perfis import PERFIL_PADRAO, sortear_perfil

PASTA_DE_IMAGENS = "imagens"
ARQUIVO_DE_METADADOS = "metadata.jsonl"
ARQUIVO_DE_MANIFESTO = "manifesto.jsonl"
QUALIDADE_DE_SAIDA = 92
NOTAS_POR_TAREFA = 8


@dataclass(frozen=True)
class RegistroDaNota:
    id: str
    semente: int
    layout: str
    perfil: str
    arquivo: str
    sha256: str
    itens: int
    largura: int
    altura: int


@cache
def _catalogo():
    return carregar_catalogo()


def _gerar_nota_em_disco(
    pasta: Path, com_perfis: bool, semente: int
) -> tuple[RegistroDaNota, str]:
    nota = gerar_nota(semente, _catalogo())
    layout = random.Random(semente).choice(list(Layout))
    perfil = sortear_perfil(semente) if com_perfis else PERFIL_PADRAO
    foto = degradar(
        desenhar_cupom(compor_cupom(nota, layout, semente), semente), semente, perfil
    )
    identificador = f"nota_{semente:07d}"
    arquivo = f"{PASTA_DE_IMAGENS}/{identificador}.jpg"
    caminho = pasta / arquivo
    foto.save(caminho, quality=QUALIDADE_DE_SAIDA)
    rotulo = json.dumps(
        {"gt_parse": nota.rotulo().model_dump(mode="json")}, ensure_ascii=False
    )
    metadados = json.dumps(
        {"file_name": arquivo, "ground_truth": rotulo}, ensure_ascii=False
    )
    registro = RegistroDaNota(
        id=identificador,
        semente=semente,
        layout=layout.value,
        perfil=perfil.nome,
        arquivo=arquivo,
        sha256=hashlib.sha256(caminho.read_bytes()).hexdigest(),
        itens=len(nota.itens),
        largura=foto.width,
        altura=foto.height,
    )
    return registro, metadados


def _escrever_linhas(arquivo: Path, linhas: list[str]) -> None:
    arquivo.write_text("".join(f"{linha}\n" for linha in linhas), encoding="utf-8")


def gerar_notas(
    pasta: Path,
    sementes: Sequence[int],
    processos: int = 1,
    com_perfis: bool = False,
) -> list[RegistroDaNota]:
    if (pasta / ARQUIVO_DE_METADADOS).exists():
        raise FileExistsError(f"{pasta} já contém um lote")
    (pasta / PASTA_DE_IMAGENS).mkdir(parents=True, exist_ok=True)
    gerar = partial(_gerar_nota_em_disco, pasta, com_perfis)
    if processos == 1:
        resultados = [gerar(semente) for semente in sementes]
    else:
        with ProcessPoolExecutor(processos) as executor:
            resultados = list(executor.map(gerar, sementes, chunksize=NOTAS_POR_TAREFA))
    registros = [registro for registro, _ in resultados]
    _escrever_linhas(pasta / ARQUIVO_DE_METADADOS, [m for _, m in resultados])
    _escrever_linhas(
        pasta / ARQUIVO_DE_MANIFESTO,
        [json.dumps(asdict(registro)) for registro in registros],
    )
    return registros


def gerar_lote(
    pasta: Path,
    quantidade: int,
    semente_inicial: int = 0,
    processos: int = 1,
    com_perfis: bool = False,
) -> list[RegistroDaNota]:
    sementes = range(semente_inicial, semente_inicial + quantidade)
    return gerar_notas(pasta, sementes, processos, com_perfis)


def main(argumentos: list[str] | None = None) -> None:
    analisador = argparse.ArgumentParser(
        description="Gera um lote de notas sintéticas: imagens, metadata.jsonl e manifesto."
    )
    analisador.add_argument("--saida", type=Path, required=True)
    analisador.add_argument("--quantidade", type=int, required=True)
    analisador.add_argument("--semente-inicial", type=int, default=0)
    analisador.add_argument("--processos", type=int, default=os.cpu_count() or 1)
    analisador.add_argument("--perfis", action="store_true")
    parametros = analisador.parse_args(argumentos)
    registros = gerar_lote(
        parametros.saida,
        parametros.quantidade,
        parametros.semente_inicial,
        parametros.processos,
        parametros.perfis,
    )
    print(f"{len(registros)} notas geradas em {parametros.saida}")


if __name__ == "__main__":
    main()
