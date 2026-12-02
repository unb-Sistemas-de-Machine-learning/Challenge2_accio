from functools import cache

from receitas.embeddings import Codificador, carregar_codificador


@cache
def _modelo() -> Codificador:
    return carregar_codificador()


def codificar(textos: list[str]):
    """Carrega o MiniLM na primeira busca e o reaproveita nas seguintes."""
    return _modelo()(textos)
