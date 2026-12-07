import argparse
import json
import time
from pathlib import Path

import torch

from conjunto_real.conjunto import (
    ErroDeConfiguracao,
    carregar_conjunto_real,
    pasta_das_notas_reais,
)
from inferencia.leitor import LeitorDeNotas
from medicao.relatorio import etiquetas_do_manifesto, medir, resumir
from treino.dados import ler_lote
from treino.donut import gerar_textos


def _conjunto_sintetico(pasta: Path):
    amostras = ler_lote(pasta)
    return amostras, etiquetas_do_manifesto(pasta, amostras), {}


def _conjunto_real(pasta: str | None):
    resultado = carregar_conjunto_real(pasta_das_notas_reais(pasta))
    return (
        resultado.amostras,
        {"enquadramento": resultado.enquadramentos},
        {"avisos": resultado.contar_avisos()},
    )


def main(argumentos: list[str] | None = None) -> None:
    analisador = argparse.ArgumentParser(
        prog="python -m medicao",
        description="Mede o OCR no conjunto sintético de teste ou nas notas reais.",
    )
    analisador.add_argument("--adaptador", type=Path, required=True)
    analisador.add_argument(
        "--dispositivo", choices=["cpu", "mps", "cuda"], default="cpu"
    )
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("--saida", type=Path, help="onde gravar o relatório em JSON")
    comandos = analisador.add_subparsers(dest="conjunto", required=True)
    sintetico = comandos.add_parser("sintetico", parents=[comum])
    sintetico.add_argument("--pasta", type=Path, required=True)
    sintetico.add_argument("--textos", type=Path, help="onde guardar os textos gerados")
    real = comandos.add_parser("real", parents=[comum])
    real.add_argument("--pasta", help="padrão: variável de ambiente NOTAS_REAIS_DIR")
    analisador.add_argument(
        "--saida", type=Path, help="onde gravar o relatório em JSON"
    )
    parametros = analisador.parse_args(argumentos)

    try:
        if parametros.conjunto == "sintetico":
            amostras, etiquetas, ressalvas = _conjunto_sintetico(parametros.pasta)
        else:
            amostras, etiquetas, ressalvas = _conjunto_real(parametros.pasta)
    except ErroDeConfiguracao as erro:
        raise SystemExit(f"Erro: {erro}") from erro

    leitor = LeitorDeNotas.carregar(
        parametros.adaptador, dispositivo=torch.device(parametros.dispositivo)
    )
    inicio = time.perf_counter()
    textos = gerar_textos(leitor.donut, amostras)
    segundos = time.perf_counter() - inicio

    relatorio = {
        "adaptador": parametros.adaptador.name,
        "entrada": {
            "altura": leitor.donut.entrada.altura,
            "largura": leitor.donut.entrada.largura,
        },
        "conjunto": parametros.conjunto,
        "segundos_por_nota": segundos / len(amostras),
        **ressalvas,
        **medir(textos, [a.rotulo for a in amostras], etiquetas),
    }
    print(resumir(relatorio))
    print(f"\n{segundos / len(amostras):.1f} s por nota ({len(amostras)} notas)")
    if ressalvas:
        print(f"Ressalvas do conjunto real: {ressalvas['avisos']}")
    if parametros.saida:
        parametros.saida.write_text(
            json.dumps(relatorio, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    if parametros.conjunto == "sintetico" and parametros.textos:
        parametros.textos.write_text(json.dumps(textos), encoding="utf-8")


if __name__ == "__main__":
    main()
