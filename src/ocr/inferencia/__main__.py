import argparse
import json
import time
from pathlib import Path

import torch

from inferencia.leitor import LeitorDeNotas


def main(argumentos: list[str] | None = None) -> None:
    analisador = argparse.ArgumentParser(
        prog="python -m inferencia",
        description="Lê fotos de notas com o adaptador treinado e mede o tempo.",
    )
    analisador.add_argument("--adaptador", type=Path, required=True)
    analisador.add_argument("--imagens", type=Path, nargs="+", required=True)
    analisador.add_argument("--dispositivo", choices=["cpu", "mps", "cuda"])
    parametros = analisador.parse_args(argumentos)

    inicio = time.perf_counter()
    leitor = LeitorDeNotas.carregar(
        parametros.adaptador,
        dispositivo=torch.device(parametros.dispositivo)
        if parametros.dispositivo
        else None,
    )
    print(f"Modelo carregado em {time.perf_counter() - inicio:.1f} s")
    tempos = []
    for caminho in parametros.imagens:
        leitura = leitor.ler(caminho.read_bytes())
        tempos.append(leitura.segundos)
        resultado = (
            leitura.nota.model_dump(mode="json")
            if leitura.nota
            else f"inválido: {leitura.motivo_da_invalidez}"
        )
        print(f"{caminho.name}: {leitura.segundos:.1f} s")
        print(json.dumps(resultado, ensure_ascii=False))
    print(f"Média: {sum(tempos) / len(tempos):.1f} s por nota ({len(tempos)} notas)")


if __name__ == "__main__":
    main()
