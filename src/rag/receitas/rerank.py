from collections.abc import Callable, Sequence

MODELO = "cross-encoder/ms-marco-MiniLM-L-6-v2"
LIMITE_REORDENADO = 5

Reordenador = Callable[[str, Sequence[str]], Sequence[float]]


def texto_para_rerank(titulo: str, ner: str) -> str:
    return f"{titulo}. {ner}"


def carregar_reordenador(modelo: str = MODELO) -> Reordenador:
    from sentence_transformers import CrossEncoder

    cross_encoder = CrossEncoder(modelo, device="cpu")

    def pontuar(consulta: str, textos: Sequence[str]) -> list[float]:
        if not textos:
            return []
        pares = [(consulta, texto) for texto in textos]
        return [float(nota) for nota in cross_encoder.predict(pares)]

    return pontuar


def ranquear(
    consulta: str,
    itens: Sequence[tuple[int, str]],
    pontuar: Reordenador,
    limite: int | None = LIMITE_REORDENADO,
) -> list[tuple[int, float]]:
    if limite is not None and limite < 0:
        raise ValueError("O limite do re-rank não pode ser negativo")
    if not itens or limite == 0:
        return []
    textos = [texto for _, texto in itens]
    notas = list(pontuar(consulta, textos))
    if len(notas) != len(itens):
        raise ValueError(
            f"Reordenador devolveu {len(notas)} notas; esperadas {len(itens)}"
        )
    ordenados = sorted(
        ((id_, float(nota)) for (id_, _), nota in zip(itens, notas, strict=True)),
        key=lambda par: (-par[1], par[0]),
    )
    return ordenados if limite is None else ordenados[:limite]
