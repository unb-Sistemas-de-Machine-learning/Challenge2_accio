import argparse
import json
from pathlib import Path

from treino.avaliacao import avaliar, decidir
from treino.dados import ler_lote
from treino.formato import motivo_da_invalidez


def main(argumentos: list[str] | None = None) -> None:
    analisador = argparse.ArgumentParser(
        description="Reavalia textos já gerados pelo modelo, sem retreinar."
    )
    analisador.add_argument("--textos", type=Path, required=True)
    analisador.add_argument("--validacao", type=Path, required=True)
    analisador.add_argument("--detalhes", type=int, default=0)
    parametros = analisador.parse_args(argumentos)
    textos = json.loads(parametros.textos.read_text(encoding="utf-8"))
    amostras = ler_lote(parametros.validacao)
    metricas = avaliar(textos, [amostra.rotulo for amostra in amostras])
    print(metricas)
    print(
        "DECISÃO:",
        "seguir com o Donut" if decidir(metricas) else "NÃO atingiu o critério",
    )
    mostrados = 0
    for amostra, texto in zip(amostras, textos, strict=True):
        motivo = motivo_da_invalidez(texto)
        if motivo is None:
            continue
        print(f"\n{amostra.imagem.name}: {motivo}")
        if mostrados < parametros.detalhes:
            print(f"  fim do texto gerado: ...{texto[-200:]}")
            mostrados += 1


if __name__ == "__main__":
    main()
