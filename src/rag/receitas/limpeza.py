import csv
import hashlib
import re
from pathlib import Path

FONTE = "recipenlg_lite"
SEPARADOR = ", "
ITENS_INVALIDOS = {"", "none none"}
CAMPOS_OBRIGATORIOS = ("uid", "name", "ingredients", "steps")

LINK_OU_AVISO = re.compile(r"https?\b|www\.|private use")
MINIMO_DE_PREPARO_ANTES_DO_LINK = 150

PALAVRAS_TIPICAS_HOLANDES = re.compile(
    r"\b(?:een|het|van|met|niet|voeg|minuten|zout|bakken)\b"
)
MINIMO_DE_PALAVRAS_TIPICAS = 3
PALAVRAS_HOLANDES = re.compile(
    r"\b(?:de|het|een|en|van|met|op|je|ze|tot|voeg|bak|snijd|niet|minuten|zout"
    r"|bakken|laat|schep|doe|meng|verwarm|aan|uit|dan|ook|nog)\b"
)
PALAVRAS_INGLES = re.compile(
    r"\b(?:the|and|with|add|until|into|minutes|to|of|bowl|heat|mix|stir|over"
    r"|serve|in)\b"
)
PROPORCAO_MINIMA_HOLANDES = 0.08

SEM_CAMPO_OBRIGATORIO = "sem_campo_obrigatorio"
SEM_INGREDIENTES = "sem_ingredientes"
SEM_PREPARO = "sem_preparo"
EM_HOLANDES = "em_holandes"
NA_LISTA_DE_EXCLUSAO = "na_lista_de_exclusao"

ARQUIVO_DE_EXCLUSOES = Path(__file__).with_name("exclusoes.csv")


def ler_exclusoes(caminho: Path = ARQUIVO_DE_EXCLUSOES) -> dict[str, str]:
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        return {linha["uid"]: linha["motivo"] for linha in csv.DictReader(arquivo)}


UIDS_EXCLUIDOS = frozenset(ler_exclusoes())


def limpar_ingredientes(ingredientes: str, ner: str) -> tuple[str, str]:
    itens = ingredientes.split(SEPARADOR)
    nomes = ner.split(SEPARADOR)
    validos = [item.strip() not in ITENS_INVALIDOS for item in itens]
    if len(nomes) == len(itens):
        nomes = [nome for nome, valido in zip(nomes, validos) if valido]
    itens = [item for item, valido in zip(itens, validos) if valido]
    return SEPARADOR.join(itens), SEPARADOR.join(nomes)


def preparo_inutilizavel(preparo: str) -> bool:
    achado = LINK_OU_AVISO.search(preparo)
    if achado is None:
        return False
    return len(preparo[: achado.start()].strip()) < MINIMO_DE_PREPARO_ANTES_DO_LINK


def em_holandes(preparo: str) -> bool:
    tipicas = set(PALAVRAS_TIPICAS_HOLANDES.findall(preparo))
    if len(tipicas) >= MINIMO_DE_PALAVRAS_TIPICAS:
        return True
    holandes = len(PALAVRAS_HOLANDES.findall(preparo))
    ingles = len(PALAVRAS_INGLES.findall(preparo))
    proporcao = holandes / max(len(preparo.split()), 1)
    return holandes > ingles and proporcao > PROPORCAO_MINIMA_HOLANDES


def calcular_hash(titulo: str, ingredientes_originais: str) -> str:
    chave = f"{titulo}\x1f{ingredientes_originais}"
    return hashlib.sha256(chave.encode()).hexdigest()


def preparar_receita(linha: dict[str, str]) -> tuple[dict | None, str | None]:
    if any(not linha[campo].strip() for campo in CAMPOS_OBRIGATORIOS):
        return None, SEM_CAMPO_OBRIGATORIO
    if linha["uid"] in UIDS_EXCLUIDOS:
        return None, NA_LISTA_DE_EXCLUSAO
    ingredientes, ner = limpar_ingredientes(linha["ingredients"], linha["ner"])
    if not ingredientes:
        return None, SEM_INGREDIENTES
    if preparo_inutilizavel(linha["steps"]):
        return None, SEM_PREPARO
    if em_holandes(linha["steps"]):
        return None, EM_HOLANDES
    receita = {
        "hash": calcular_hash(linha["name"], linha["ingredients"]),
        "uid_origem": linha["uid"],
        "fonte": FONTE,
        "link": linha["link"] or None,
        "titulo": linha["name"],
        "descricao": linha["description"] or None,
        "ingredientes_texto": ingredientes,
        "ner_texto": ner,
        "instrucoes": linha["steps"],
    }
    return receita, None
