from collections import Counter
from dataclasses import dataclass

from treino.formato import validar_saida

LIMITE_JSON_VALIDO = 0.90
LIMITE_ITENS_LIDOS = 0.50


@dataclass(frozen=True)
class Metricas:
    notas: int
    json_valido: float
    json_estrito: float
    itens_lidos: float
    data_correta: float
    chave_correta: float


def decidir(metricas: Metricas) -> bool:
    return (
        metricas.json_valido >= LIMITE_JSON_VALIDO
        and metricas.itens_lidos >= LIMITE_ITENS_LIDOS
    )


def _fracao(acertos: int, total: int) -> float:
    return acertos / total if total else 0.0


def avaliar(previstos: list[str], esperados: list[dict]) -> Metricas:
    if len(previstos) != len(esperados):
        raise ValueError("previstos e esperados precisam ter o mesmo tamanho")
    validos = estritos = datas = chaves = com_chave = 0
    itens_lidos = itens_esperados = 0
    for texto, esperado in zip(previstos, esperados, strict=True):
        previsto = validar_saida(texto)
        estritos += validar_saida(texto, tolerante=False) is not None
        descricoes_esperadas = Counter(i["descricao"] for i in esperado["itens"])
        itens_esperados += sum(descricoes_esperadas.values())
        com_chave += bool(esperado.get("chave_acesso"))
        if previsto is None:
            continue
        validos += 1
        descricoes_previstas = Counter(i.descricao for i in previsto.itens)
        itens_lidos += sum((descricoes_esperadas & descricoes_previstas).values())
        datas += previsto.data.isoformat() == esperado["data"]
        chaves += previsto.chave_acesso == esperado.get("chave_acesso")
    return Metricas(
        notas=len(esperados),
        json_valido=_fracao(validos, len(esperados)),
        json_estrito=_fracao(estritos, len(esperados)),
        itens_lidos=_fracao(itens_lidos, itens_esperados),
        data_correta=_fracao(datas, len(esperados)),
        chave_correta=_fracao(chaves, com_chave),
    )
