from dataclasses import dataclass

FILTROS_DE_IGUALDADE = ("culinaria", "categoria")
FILTROS_DE_MAXIMO = {
    "tempo_max": "tempo_min",
    "kcal_max": "kcal",
    "gordura_max": "gordura_g",
    "acucar_max": "acucar_g",
}


@dataclass(frozen=True)
class Filtros:
    culinaria: str | None = None
    categoria: str | None = None
    tempo_max: int | None = None
    kcal_max: float | None = None
    gordura_max: float | None = None
    acucar_max: float | None = None
    ingredientes: tuple[str, ...] = ()
    despensa: tuple[str, ...] = ()


def condicao_de_ingrediente(parametro: str) -> str:
    consulta = f"phraseto_tsquery('english', %({parametro})s)"
    return (
        f"(tsv @@ {consulta} AND EXISTS ("
        "SELECT 1 FROM unnest(string_to_array(ner_texto, ', ')) AS item "
        f"WHERE to_tsvector('english', item) @@ {consulta}))"
    )


def montar_filtros(filtros: Filtros) -> tuple[str, dict]:
    condicoes: list[str] = []
    parametros: dict = {}

    for campo in FILTROS_DE_IGUALDADE:
        valor = getattr(filtros, campo)
        if valor is not None:
            condicoes.append(f"lower({campo}) = lower(%({campo})s)")
            parametros[campo] = valor

    for campo, coluna in FILTROS_DE_MAXIMO.items():
        valor = getattr(filtros, campo)
        if valor is not None:
            condicoes.append(f"{coluna} <= %({campo})s")
            parametros[campo] = valor

    def adicionar_ingredientes(campo: str) -> list[str]:
        nomes = getattr(filtros, campo)
        if isinstance(nomes, str) or any(not nome.strip() for nome in nomes):
            raise ValueError(f"{campo} deve ser uma lista de nomes não vazios")
        parciais = []
        for indice, nome in enumerate(nomes):
            parametro = f"{campo}_{indice}"
            parametros[parametro] = nome
            parciais.append(condicao_de_ingrediente(parametro))
        return parciais

    condicoes += adicionar_ingredientes("ingredientes")
    da_despensa = adicionar_ingredientes("despensa")
    if da_despensa:
        condicoes.append(f"({' OR '.join(da_despensa)})")

    return " AND ".join(condicoes) or "TRUE", parametros
