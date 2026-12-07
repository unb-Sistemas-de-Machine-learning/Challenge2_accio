from functools import cache

from receitas.embeddings import Codificador, carregar_codificador
from receitas.rerank import Reordenador, carregar_reordenador


@cache
def _modelo() -> Codificador:
    return carregar_codificador()


@cache
def _modelo_de_rerank() -> Reordenador:
    return carregar_reordenador()


def codificar(textos: list[str]):
    """Carrega o MiniLM na primeira busca e o reaproveita nas seguintes."""
    return _modelo()(textos)


def reordenar(consulta: str, textos: list[str]):
    """Mesmo esquema para o cross-encoder do re-rank."""
    return _modelo_de_rerank()(consulta, textos)
