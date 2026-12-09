from collections.abc import Mapping, Sequence
from dataclasses import dataclass

K_PADRAO = 60


@dataclass(frozen=True)
class Fundido:
    id: int
    pontuacao: float
    posicoes: dict[str, int]


def fundir_rrf(listas: Mapping[str, Sequence[int]], k: int = K_PADRAO) -> list[Fundido]:
    posicoes: dict[int, dict[str, int]] = {}
    for nome, ids in listas.items():
        for posicao, id_ in enumerate(ids, start=1):
            posicoes.setdefault(id_, {}).setdefault(nome, posicao)
    fundidos = [
        Fundido(id_, sum(1 / (k + p) for p in onde.values()), onde)
        for id_, onde in posicoes.items()
    ]
    return sorted(fundidos, key=lambda f: (-f.pontuacao, f.id))
