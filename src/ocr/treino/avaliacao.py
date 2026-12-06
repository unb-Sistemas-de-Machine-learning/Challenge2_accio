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
    quantidade_correta: float = 0.0
    unidade_correta: float = 0.0
    notas_corretas: float = 0.0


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


def _pares_de_itens_lidos(esperado: dict, previsto) -> list[tuple[dict, object]]:
    disponiveis: dict[str, list] = {}
    for item in previsto.itens:
        disponiveis.setdefault(item.descricao, []).append(item)
    pares = []
    for item in esperado["itens"]:
        candidatos = disponiveis.get(item["descricao"])
        if candidatos:
            pares.append((item, candidatos.pop(0)))
    return pares


def _itens_por_inteiro(itens) -> Counter:
    return Counter(
        (i["descricao"], round(float(i["quantidade"]), 3), str(i["unidade"]))
        for i in itens
    )


def _nota_toda_correta(esperado: dict, previsto) -> bool:
    previstos = _itens_por_inteiro(
        {
            "descricao": i.descricao,
            "quantidade": i.quantidade,
            "unidade": i.unidade.value,
        }
        for i in previsto.itens
    )
    if previstos != _itens_por_inteiro(esperado["itens"]):
        return False
    data = esperado.get("data")
    return data is None or previsto.data.isoformat() == data


def avaliar(previstos: list[str], esperados: list[dict]) -> Metricas:
    if len(previstos) != len(esperados):
        raise ValueError("previstos e esperados precisam ter o mesmo tamanho")
    validos = estritos = datas = com_data = chaves = com_chave = corretas = 0
    itens_lidos = itens_proximos = itens_esperados = 0
    pares_total = quantidades = unidades = 0
    for texto, esperado in zip(previstos, esperados, strict=True):
        previsto = validar_saida(texto)
        estritos += validar_saida(texto, tolerante=False) is not None
        descricoes_esperadas = Counter(i["descricao"] for i in esperado["itens"])
        itens_esperados += sum(descricoes_esperadas.values())
        com_chave += bool(esperado.get("chave_acesso"))
        com_data += esperado.get("data") is not None
        if previsto is None:
            continue
        validos += 1
        descricoes_previstas = Counter(i.descricao for i in previsto.itens)
        itens_lidos += sum((descricoes_esperadas & descricoes_previstas).values())
        itens_proximos += _itens_proximos(descricoes_esperadas, descricoes_previstas)
        if esperado.get("data") is not None:
            datas += previsto.data.isoformat() == esperado["data"]
        chaves += previsto.chave_acesso == esperado.get("chave_acesso")
        for item, lido in _pares_de_itens_lidos(esperado, previsto):
            pares_total += 1
            quantidades += abs(lido.quantidade - float(item["quantidade"])) < 1e-6
            unidades += lido.unidade.value == str(item["unidade"])
        corretas += _nota_toda_correta(esperado, previsto)
    return Metricas(
        notas=len(esperados),
        json_valido=_fracao(validos, len(esperados)),
        json_estrito=_fracao(estritos, len(esperados)),
        itens_lidos=_fracao(itens_lidos, itens_esperados),
        itens_proximos=_fracao(itens_proximos, itens_esperados),
        data_correta=_fracao(datas, com_data),
        chave_correta=_fracao(chaves, com_chave),
        quantidade_correta=_fracao(quantidades, pares_total),
        unidade_correta=_fracao(unidades, pares_total),
        notas_corretas=_fracao(corretas, len(esperados)),
    )
