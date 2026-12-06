import json
import subprocess
import time
from dataclasses import asdict
from pathlib import Path

import torch

from treino.avaliacao import Metricas, avaliar
from treino.dados import ler_lote
from treino.donut import (
    LIMITE_DE_POSICOES_DO_DECODER,
    carregar,
    gerar_textos,
    medir_tokens,
    salvar_adaptador,
    treinar,
)
from treino.entrada import ENTRADA_PADRAO, Entrada

ARQUIVO_DO_REGISTRO = "run.json"
ARQUIVO_DOS_TEXTOS = "textos.json"


def commit_do_codigo() -> str | None:
    try:
        saida = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            cwd=Path(__file__).parent,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return saida.stdout.strip()


def montar_registro(
    rodada: str,
    descricao_do_dataset: dict,
    configuracao: dict,
    metricas: Metricas,
    curva: list[dict],
    tempos: dict,
    perdas: list[float],
    maior_alvo: int,
    gpu: str | None,
    memoria_maxima_gb: float | None,
) -> dict:
    return {
        "rodada": rodada,
        "dataset": {
            "versao": descricao_do_dataset["versao"],
            "gerador_commit": descricao_do_dataset.get("gerador_commit"),
            "sha256_do_manifesto": descricao_do_dataset["sha256_do_manifesto"],
        },
        "codigo_commit": commit_do_codigo(),
        "configuracao": configuracao,
        "maior_alvo_em_tokens": maior_alvo,
        "gpu": gpu,
        "memoria_maxima_gb": memoria_maxima_gb,
        "tempos_em_segundos": tempos,
        "perda": {"inicio": perdas[0], "fim": perdas[-1]},
        "metricas": asdict(metricas),
        "curva": curva,
    }


def executar_rodada(
    dataset: Path,
    rodada: str,
    notas_de_treino: int,
    epocas: int,
    saida: Path,
    tamanho_do_lote: int = 2,
    taxa_de_aprendizado: float = 2e-4,
    semente: int = 0,
    avaliar_a_cada: int = 0,
    entrada: Entrada = ENTRADA_PADRAO,
) -> dict:
    descricao = json.loads((dataset / "dataset.json").read_text(encoding="utf-8"))
    treino = ler_lote(dataset / "train")[:notas_de_treino]
    validacao = ler_lote(dataset / "validation")
    if len(treino) < notas_de_treino:
        raise ValueError(
            f"o dataset tem {len(treino)} notas de treino, e a rodada pede {notas_de_treino}"
        )
    donut = carregar(entrada=entrada)
    maior_alvo = max(medir_tokens(donut, treino + validacao))
    if maior_alvo >= LIMITE_DE_POSICOES_DO_DECODER:
        raise ValueError(
            f"há nota com {maior_alvo} tokens, acima do limite do decoder "
            f"({LIMITE_DE_POSICOES_DO_DECODER - 1}); o rótulo seria cortado"
        )
    saida.mkdir(parents=True, exist_ok=True)
    esperadas = [a.rotulo for a in validacao]
    curva: list[dict] = []

    def medir_no_meio(epoca: int) -> None:
        if not avaliar_a_cada or epoca % avaliar_a_cada or epoca == epocas:
            return
        parcial = avaliar(gerar_textos(donut, validacao), esperadas)
        curva.append({"epoca": epoca, **asdict(parcial)})
        salvar_adaptador(donut, saida)
        print(
            f"[época {epoca}] itens lidos {parcial.itens_lidos:.0%} | "
            f"JSON válido {parcial.json_valido:.0%}"
        )

    inicio = time.time()
    perdas = treinar(
        donut,
        treino,
        epocas=epocas,
        tamanho_do_lote=tamanho_do_lote,
        taxa_de_aprendizado=taxa_de_aprendizado,
        semente=semente,
        depois_da_epoca=medir_no_meio,
    )
    tempo_de_treino = time.time() - inicio
    salvar_adaptador(donut, saida)

    inicio = time.time()
    textos = gerar_textos(donut, validacao)
    tempo_de_avaliacao = time.time() - inicio
    metricas = avaliar(textos, esperadas)
    curva.append({"epoca": epocas, **asdict(metricas)})
    (saida / ARQUIVO_DOS_TEXTOS).write_text(json.dumps(textos), encoding="utf-8")

    com_gpu = torch.cuda.is_available()
    registro = montar_registro(
        rodada=rodada,
        descricao_do_dataset=descricao,
        configuracao={
            "notas_de_treino": len(treino),
            "notas_de_validacao": len(validacao),
            "epocas": epocas,
            "tamanho_do_lote": tamanho_do_lote,
            "taxa_de_aprendizado": taxa_de_aprendizado,
            "semente": semente,
            "entrada": {"altura": entrada.altura, "largura": entrada.largura},
        },
        metricas=metricas,
        curva=curva,
        tempos={"treino": tempo_de_treino, "avaliacao": tempo_de_avaliacao},
        perdas=perdas,
        maior_alvo=maior_alvo,
        gpu=torch.cuda.get_device_name(0) if com_gpu else None,
        memoria_maxima_gb=torch.cuda.max_memory_allocated() / 2**30
        if com_gpu
        else None,
    )
    (saida / ARQUIVO_DO_REGISTRO).write_text(
        json.dumps(registro, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return registro
