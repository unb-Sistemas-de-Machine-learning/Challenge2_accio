import argparse
import hashlib
import json
import os
import subprocess
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

from gerador.catalogo import carregar_catalogo
from gerador.conteudo import gerar_nota
from gerador.esquema import Nota
from gerador.lote import (
    ARQUIVO_DE_MANIFESTO,
    ARQUIVO_DE_METADADOS,
    RegistroDaNota,
    gerar_notas,
)

ARQUIVO_DO_DATASET = "dataset.json"
SEMENTE_INICIAL_POR_DIVISAO = {
    "train": 1_000_000,
    "validation": 2_000_000,
    "test": 3_000_000,
}
TAMANHO_DA_FAIXA_DE_SEMENTES = 1_000_000


def assinatura_dos_itens(nota: Nota) -> str:
    itens = sorted(
        (item.descricao, item.quantidade, item.unidade.value) for item in nota.itens
    )
    return hashlib.sha256(json.dumps(itens).encode()).hexdigest()


def escolher_sementes(
    divisao: str,
    quantidade: int,
    rotulo_da_semente: Callable[[int], Nota],
    chaves_vistas: set[str | None],
    itens_vistos: set[str],
) -> list[int]:
    inicio = SEMENTE_INICIAL_POR_DIVISAO[divisao]
    limite = inicio + TAMANHO_DA_FAIXA_DE_SEMENTES
    sementes: list[int] = []
    semente = inicio
    while len(sementes) < quantidade:
        if semente >= limite:
            raise ValueError(f"A faixa de sementes de {divisao} acabou")
        nota = rotulo_da_semente(semente)
        repetida = (
            nota.chave_acesso in chaves_vistas
            or assinatura_dos_itens(nota) in itens_vistos
        )
        if not repetida:
            sementes.append(semente)
        semente += 1
    return sementes


def _commit_do_gerador() -> str | None:
    try:
        resultado = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            cwd=Path(__file__).parent,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return resultado.stdout.strip()


def _escrever_json_por_linha(arquivo: Path, itens: list[dict]) -> None:
    arquivo.write_text(
        "".join(json.dumps(item) + "\n" for item in itens), encoding="utf-8"
    )


def gerar_dataset(
    pasta: Path,
    versao: str,
    quantidades: dict[str, int],
    processos: int = 1,
) -> dict:
    if (pasta / ARQUIVO_DO_DATASET).exists():
        raise FileExistsError(f"{pasta} já contém um dataset")
    catalogo = carregar_catalogo()

    def rotulo(semente: int) -> Nota:
        return gerar_nota(semente, catalogo).rotulo()

    chaves_vistas: set[str | None] = set()
    itens_vistos: set[str] = set()
    manifesto: list[dict] = []
    sementes_por_divisao: dict[str, list[int]] = {}
    for divisao in SEMENTE_INICIAL_POR_DIVISAO:
        sementes = escolher_sementes(
            divisao, quantidades[divisao], rotulo, chaves_vistas, itens_vistos
        )
        registros = gerar_notas(pasta / divisao, sementes, processos, com_perfis=True)
        sementes_por_divisao[divisao] = sementes
        for semente in sementes:
            nota = rotulo(semente)
            chaves_vistas.add(nota.chave_acesso)
            itens_vistos.add(assinatura_dos_itens(nota))
        manifesto += [_registro_global(registro, divisao) for registro in registros]
    _escrever_json_por_linha(pasta / ARQUIVO_DE_MANIFESTO, manifesto)
    descricao = {
        "versao": versao,
        "gerador_commit": _commit_do_gerador(),
        "divisoes": {
            divisao: {
                "notas": len(sementes),
                "semente_inicial": SEMENTE_INICIAL_POR_DIVISAO[divisao],
                "primeira_semente": sementes[0],
                "ultima_semente": sementes[-1],
            }
            for divisao, sementes in sementes_por_divisao.items()
        },
        "sha256_do_manifesto": hashlib.sha256(
            (pasta / ARQUIVO_DE_MANIFESTO).read_bytes()
        ).hexdigest(),
    }
    (pasta / ARQUIVO_DO_DATASET).write_text(
        json.dumps(descricao, indent=2) + "\n", encoding="utf-8"
    )
    return descricao


def _registro_global(registro: RegistroDaNota, divisao: str) -> dict:
    campos = asdict(registro)
    campos["arquivo"] = f"{divisao}/{registro.arquivo}"
    return {**campos, "divisao": divisao}


def _ler_json_por_linha(arquivo: Path) -> list[dict]:
    return [json.loads(linha) for linha in arquivo.read_text().splitlines()]


def _repetidos_entre_divisoes(
    valores_por_divisao: dict[str, set], rotulo: str
) -> list[str]:
    problemas = []
    divisoes = list(valores_por_divisao)
    for i, primeira in enumerate(divisoes):
        for segunda in divisoes[i + 1 :]:
            comuns = valores_por_divisao[primeira] & valores_por_divisao[segunda]
            if comuns:
                problemas.append(
                    f"{len(comuns)} {rotulo} em comum entre {primeira} e {segunda}"
                )
    return problemas


def verificar_dataset(pasta: Path) -> list[str]:
    problemas: list[str] = []
    ids, sementes, hashes, chaves, itens = {}, {}, {}, {}, {}
    for divisao in SEMENTE_INICIAL_POR_DIVISAO:
        manifesto = _ler_json_por_linha(pasta / divisao / ARQUIVO_DE_MANIFESTO)
        metadados = _ler_json_por_linha(pasta / divisao / ARQUIVO_DE_METADADOS)
        rotulos = {m["file_name"]: m["ground_truth"] for m in metadados}
        ids[divisao] = {r["id"] for r in manifesto}
        sementes[divisao] = {r["semente"] for r in manifesto}
        hashes[divisao] = {r["sha256"] for r in manifesto}
        chaves[divisao], itens[divisao] = set(), set()
        for registro in manifesto:
            imagem = pasta / divisao / registro["arquivo"]
            if not imagem.is_file():
                problemas.append(f"{divisao}: falta a imagem {registro['arquivo']}")
            elif hashlib.sha256(imagem.read_bytes()).hexdigest() != registro["sha256"]:
                problemas.append(f"{divisao}: hash diferente em {registro['arquivo']}")
            if registro["arquivo"] not in rotulos:
                problemas.append(f"{divisao}: sem rótulo em {registro['arquivo']}")
                continue
            nota = Nota.model_validate(
                json.loads(rotulos[registro["arquivo"]])["gt_parse"]
            )
            if nota.chave_acesso is not None:
                chaves[divisao].add(nota.chave_acesso)
            itens[divisao].add(assinatura_dos_itens(nota))
        if len(manifesto) != len(metadados):
            problemas.append(
                f"{divisao}: manifesto e metadados têm tamanhos diferentes"
            )
    for valores, rotulo in (
        (ids, "ids"),
        (sementes, "sementes"),
        (hashes, "imagens idênticas"),
        (chaves, "chaves de acesso"),
        (itens, "listas de itens idênticas"),
    ):
        problemas += _repetidos_entre_divisoes(valores, rotulo)
    total = sum(len(v) for v in ids.values())
    global_ = _ler_json_por_linha(pasta / ARQUIVO_DE_MANIFESTO)
    if len(global_) != total:
        problemas.append("manifesto global não bate com as divisões")
    return problemas


def main(argumentos: list[str] | None = None) -> None:
    analisador = argparse.ArgumentParser(
        description="Gera o dataset sintético em três divisões e verifica vazamentos."
    )
    comandos = analisador.add_subparsers(dest="comando", required=True)
    gerar = comandos.add_parser("gerar")
    gerar.add_argument("--saida", type=Path, required=True)
    gerar.add_argument("--versao", required=True)
    gerar.add_argument("--treino", type=int, required=True)
    gerar.add_argument("--validacao", type=int, required=True)
    gerar.add_argument("--teste", type=int, required=True)
    gerar.add_argument("--processos", type=int, default=os.cpu_count() or 1)
    verificar = comandos.add_parser("verificar")
    verificar.add_argument("--saida", type=Path, required=True)
    parametros = analisador.parse_args(argumentos)
    if parametros.comando == "gerar":
        descricao = gerar_dataset(
            parametros.saida,
            parametros.versao,
            {
                "train": parametros.treino,
                "validation": parametros.validacao,
                "test": parametros.teste,
            },
            parametros.processos,
        )
        print(f"Dataset {descricao['versao']} gerado em {parametros.saida}")
    problemas = verificar_dataset(parametros.saida)
    for problema in problemas:
        print(f"PROBLEMA: {problema}")
    if problemas:
        raise SystemExit(1)
    print("Verificação ok: divisões sem sobreposição")


if __name__ == "__main__":
    main()
