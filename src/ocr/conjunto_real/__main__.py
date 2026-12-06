import argparse
import sys
from pathlib import Path

from conjunto_real.conjunto import (
    META_DE_NOTAS,
    ErroDeConfiguracao,
    criar_esqueletos,
    pasta_das_notas_reais,
    validar_pasta,
)


def main(argumentos: list[str] | None = None) -> int:
    analisador = argparse.ArgumentParser(
        prog="python -m conjunto_real",
        description="Valida as anotações das notas reais contra o esquema do OCR.",
    )
    comandos = analisador.add_subparsers(dest="comando", required=True)
    validar = comandos.add_parser("validar")
    esqueleto = comandos.add_parser(
        "esqueleto", help="cria o JSON em branco ao lado de cada foto sem anotação"
    )
    esqueleto.add_argument("--anotado-por", required=True)
    for comando in (validar, esqueleto):
        comando.add_argument(
            "--pasta", type=Path, help="padrão: variável de ambiente NOTAS_REAIS_DIR"
        )
    parametros = analisador.parse_args(argumentos)
    try:
        pasta = pasta_das_notas_reais(
            str(parametros.pasta) if parametros.pasta else None
        )
    except ErroDeConfiguracao as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 2
    if parametros.comando == "esqueleto":
        criados = criar_esqueletos(pasta, parametros.anotado_por)
        print(f"{len(criados)} esqueleto(s) criado(s) em {pasta}")
        return 0
    resultado = validar_pasta(pasta)
    for problema in resultado.problemas:
        print(f"{problema.arquivo}: {problema.mensagem}")
    for aviso in resultado.avisos:
        print(f"aviso, {aviso.arquivo}: {aviso.mensagem}")
    print(
        f"{len(resultado.amostras)} nota(s) válida(s), {resultado.itens} itens, "
        f"{len(resultado.problemas)} problema(s), {len(resultado.avisos)} aviso(s). "
        f"Meta: {META_DE_NOTAS} notas."
    )
    return 0 if resultado.valido else 1


if __name__ == "__main__":
    sys.exit(main())
