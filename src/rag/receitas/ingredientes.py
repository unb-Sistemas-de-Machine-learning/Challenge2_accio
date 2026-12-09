import re
from fractions import Fraction

from receitas.limpeza import SEPARADOR

SINONIMOS_DE_UNIDADE = {
    "cup": ("cup", "cups", "c"),
    "tablespoon": ("tablespoon", "tablespoons", "tbsp", "tbsps", "tbs", "tbl", "T"),
    "teaspoon": ("teaspoon", "teaspoons", "tsp", "tsps", "t"),
    "fluid_ounce": ("fl oz", "fluid ounce", "fluid ounces"),
    "ounce": ("ounce", "ounces", "oz"),
    "pound": ("pound", "pounds", "lb", "lbs"),
    "gram": ("gram", "grams", "g", "gr"),
    "kilogram": ("kilogram", "kilograms", "kg"),
    "milliliter": ("milliliter", "milliliters", "ml"),
    "liter": ("liter", "liters", "litre", "litres", "l"),
    "pint": ("pint", "pints", "pt"),
    "quart": ("quart", "quarts", "qt"),
    "gallon": ("gallon", "gallons", "gal"),
    "pinch": ("pinch", "pinches"),
    "dash": ("dash", "dashes"),
    "clove": ("clove", "cloves"),
    "slice": ("slice", "slices"),
    "stick": ("stick", "sticks"),
    "can": ("can", "cans"),
    "jar": ("jar", "jars"),
    "package": (
        "package",
        "packages",
        "pkg",
        "packet",
        "packets",
        "bag",
        "bags",
        "box",
        "boxes",
        "container",
        "containers",
    ),
    "bunch": ("bunch", "bunches"),
    "sprig": ("sprig", "sprigs"),
    "head": ("head", "heads"),
    "piece": ("piece", "pieces"),
    "stalk": ("stalk", "stalks"),
    "handful": ("handful", "handfuls"),
}
UNIDADE_POR_SINONIMO = {
    sinonimo: unidade
    for unidade, sinonimos in SINONIMOS_DE_UNIDADE.items()
    for sinonimo in sinonimos
}
EMBALAGENS = {"can", "jar", "package"}
ADJETIVOS_ANTES_DA_VIRGULA = frozenset(
    {
        "boneless",
        "skinless",
        "bone-in",
        "skin-on",
        "large",
        "medium",
        "small",
        "extra",
        "lean",
        "firm",
        "ripe",
        "fresh",
        "whole",
        "peeled",
    }
)

FRACOES_UNICODE = {
    "½": "1/2",
    "⅓": "1/3",
    "⅔": "2/3",
    "¼": "1/4",
    "¾": "3/4",
    "⅛": "1/8",
}

NUMERO = r"\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?"
QUANTIDADE = re.compile(rf"^(?P<a>{NUMERO})(?:\s*(?:-|to)\s*(?P<b>{NUMERO}))?\s*")
UNIDADE = re.compile(
    r"^(?P<unidade>fl\.?\s*oz|fluid ounces?|[a-zA-Z]+)\.?(?=\s|$)",
)


def ler_numero(texto: str) -> float:
    return float(sum(Fraction(parte) for parte in texto.split()))


def ler_quantidade(texto: str) -> tuple[float | None, str]:
    achado = QUANTIDADE.match(texto)
    if achado is None:
        return None, texto
    inicio = ler_numero(achado["a"])
    fim = ler_numero(achado["b"]) if achado["b"] else inicio
    return (inicio + fim) / 2, texto[achado.end() :]


def ler_unidade(texto: str) -> tuple[str | None, str]:
    achado = UNIDADE.match(texto)
    if achado is None:
        return None, texto
    sinonimo = re.sub(r"[.\s]+", " ", achado["unidade"]).strip()
    unidade = UNIDADE_POR_SINONIMO.get(sinonimo) or UNIDADE_POR_SINONIMO.get(
        sinonimo.lower()
    )
    if unidade is None:
        return None, texto
    return unidade, texto[achado.end() :].lstrip()


def normalizar(texto: str) -> str:
    for simbolo, fracao in FRACOES_UNICODE.items():
        texto = texto.replace(simbolo, f" {fracao}")
    texto = re.sub(r"(\d)(?=[a-zA-Z])", r"\1 ", texto)
    return re.sub(r"[()]", " ", " ".join(texto.split())).strip()


def interpretar_item(texto: str) -> tuple[float | None, str | None]:
    quantidade, resto = ler_quantidade(normalizar(texto))
    if quantidade is None:
        return None, None
    tamanho, depois_do_tamanho = ler_quantidade(resto)
    if tamanho is not None:
        unidade, depois_da_unidade = ler_unidade(depois_do_tamanho)
        embalagem, _ = ler_unidade(depois_da_unidade)
        if unidade and unidade not in EMBALAGENS and embalagem in EMBALAGENS:
            return quantidade * tamanho, unidade
    unidade, _ = ler_unidade(resto)
    return quantidade, unidade


def _termina_em_adjetivo(fragmento: str) -> bool:
    _, resto = ler_quantidade(normalizar(fragmento))
    _, resto = ler_unidade(resto)
    palavras = resto.lower().split()
    return bool(palavras) and ADJETIVOS_ANTES_DA_VIRGULA.issuperset(palavras)


def agrupar_cortados_na_virgula(fragmentos: list[str]) -> list[list[int]]:
    """A fonte separa os ingredientes por vírgula, que também aparece dentro de
    um deles ("4 boneless, skinless chicken breasts")."""
    grupos: list[list[int]] = []
    for posicao, fragmento in enumerate(fragmentos):
        continua = (
            posicao > 0
            and _termina_em_adjetivo(fragmentos[posicao - 1])
            and ler_quantidade(normalizar(fragmento))[0] is None
        )
        if continua:
            grupos[-1].append(posicao)
        else:
            grupos.append([posicao])
    return grupos


def padronizar_ingredientes(ingredientes: str, ner: str) -> list[dict]:
    fragmentos = ingredientes.split(SEPARADOR)
    nomes = ner.split(SEPARADOR)
    if len(nomes) != len(fragmentos):
        nomes = [None] * len(fragmentos)
    padronizados = []
    for grupo in agrupar_cortados_na_virgula(fragmentos):
        item = SEPARADOR.join(fragmentos[posicao] for posicao in grupo)
        nome = nomes[grupo[-1]]
        quantidade, unidade = interpretar_item(item)
        padronizados.append(
            {
                "texto": item.strip(),
                "quantidade": round(quantidade, 4) if quantidade is not None else None,
                "unidade": unidade,
                "nome": nome.strip().lower() if nome else None,
            }
        )
    return padronizados
