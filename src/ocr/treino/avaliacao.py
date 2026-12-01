from collections import Counter
from dataclasses import dataclass

from treino.formato import validar_saida

LIMITE_JSON_VALIDO = 0.90
LIMITE_ITENS_LIDOS = 0.50
EDICOES_DE_UM_ITEM_PROXIMO = 2


@dataclass(frozen=True)
class Metricas:
    notas: int
    json_valido: float
    json_estrito: float
    itens_lidos: float
    itens_proximos: float
    data_correta: float
    chave_correta: float


def decidir(metricas: Metricas) -> bool:
    return (
        metricas.json_valido >= LIMITE_JSON_VALIDO
        and metricas.itens_lidos >= LIMITE_ITENS_LIDOS
    )


def distancia_de_edicao(a: str, b: str) -> int:
    anterior = list(range(len(b) + 1))
    for i, letra_a in enumerate(a, start=1):
        atual = [i]
        for j, letra_b in enumerate(b, start=1):
            atual.append(
                min(
                    anterior[j] + 1,
                    atual[j - 1] + 1,
                    anterior[j - 1] + (letra_a != letra_b),
                )
            )
        anterior = atual
    return anterior[-1]


def _itens_proximos(esperadas: Counter, previstas: Counter) -> int:
    exatas = esperadas & previstas
    sobras_previstas = list((previstas - exatas).elements())
    achadas = sum(exatas.values())
    for esperada in (esperadas - exatas).elements():
        if not sobras_previstas:
            break
        melhor = min(sobras_previstas, key=lambda p: distancia_de_edicao(esperada, p))
        if distancia_de_edicao(esperada, melhor) <= EDICOES_DE_UM_ITEM_PROXIMO:
            achadas += 1
            sobras_previstas.remove(melhor)
    return achadas


def _fracao(acertos: int, total: int) -> float:
    return acertos / total if total else 0.0


def avaliar(previstos: list[str], esperados: list[dict]) -> Metricas:
    if len(previstos) != len(esperados):
        raise ValueError("previstos e esperados precisam ter o mesmo tamanho")
    validos = estritos = datas = chaves = com_chave = 0
    itens_lidos = itens_proximos = itens_esperados = 0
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
        itens_proximos += _itens_proximos(descricoes_esperadas, descricoes_previstas)
        datas += previsto.data.isoformat() == esperado["data"]
        chaves += previsto.chave_acesso == esperado.get("chave_acesso")
    return Metricas(
        notas=len(esperados),
        json_valido=_fracao(validos, len(esperados)),
        json_estrito=_fracao(estritos, len(esperados)),
        itens_lidos=_fracao(itens_lidos, itens_esperados),
        itens_proximos=_fracao(itens_proximos, itens_esperados),
        data_correta=_fracao(datas, len(esperados)),
        chave_correta=_fracao(chaves, com_chave),
    )
