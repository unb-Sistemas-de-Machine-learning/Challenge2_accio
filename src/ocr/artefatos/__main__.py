import argparse
from pathlib import Path

from artefatos.hub import (
    ErroDeArtefato,
    baixar_dataset,
    baixar_pesos,
    publicar_dataset,
    publicar_pesos,
)


def _analisador() -> argparse.ArgumentParser:
    analisador = argparse.ArgumentParser(
        prog="python -m artefatos",
        description="Publica e baixa dataset e pesos do OCR no Hugging Face Hub privado.",
    )
    analisador.add_argument("--usuario", help="usuário do Hugging Face (ou HF_USUARIO)")
    comandos = analisador.add_subparsers(dest="comando", required=True)
    publicar_ds = comandos.add_parser("publicar-dataset")
    publicar_ds.add_argument("--pasta", type=Path, required=True)
    publicar_ds.add_argument("--versao", required=True)
    baixar_ds = comandos.add_parser("baixar-dataset")
    baixar_ds.add_argument("--versao", required=True)
    baixar_ds.add_argument("--destino", type=Path, required=True)
    publicar_pe = comandos.add_parser("publicar-pesos")
    publicar_pe.add_argument("--pasta", type=Path, required=True)
    publicar_pe.add_argument("--versao", required=True)
    publicar_pe.add_argument("--descricao", required=True)
    baixar_pe = comandos.add_parser("baixar-pesos")
    baixar_pe.add_argument("--versao", required=True)
    baixar_pe.add_argument("--destino", type=Path, required=True)
    return analisador


def main(argumentos: list[str] | None = None, api=None, baixar=None) -> None:
    parametros = _analisador().parse_args(argumentos)
    try:
        if parametros.comando == "publicar-dataset":
            repositorio = publicar_dataset(
                parametros.pasta, parametros.versao, parametros.usuario, api
            )
            print(f"Dataset {parametros.versao} publicado em {repositorio}")
        elif parametros.comando == "baixar-dataset":
            baixar_dataset(
                parametros.versao, parametros.destino, parametros.usuario, api, baixar
            )
            print(
                f"Dataset {parametros.versao} baixado e verificado em {parametros.destino}"
            )
        elif parametros.comando == "publicar-pesos":
            repositorio = publicar_pesos(
                parametros.pasta,
                parametros.versao,
                parametros.descricao,
                parametros.usuario,
                api,
            )
            print(f"Pesos {parametros.versao} publicados em {repositorio}")
        else:
            baixar_pesos(
                parametros.versao, parametros.destino, parametros.usuario, api, baixar
            )
            print(f"Pesos {parametros.versao} baixados em {parametros.destino}")
    except ErroDeArtefato as erro:
        raise SystemExit(f"ERRO: {erro}") from erro


if __name__ == "__main__":
    main()
