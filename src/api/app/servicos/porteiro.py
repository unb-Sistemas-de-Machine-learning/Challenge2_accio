import re
import unicodedata

TERMOS_DE_NAO_ALIMENTO = {
    "limpeza": (
        "DETERGENTE", "DET", "SABAO", "SAB PO", "SAB LIQ", "AMACIANTE", "AMAC",
        "DESINFETANTE", "DESINF", "ALVEJANTE", "AGUA SANITARIA", "AG SANIT",
        "LIMPADOR", "LIMPA VIDROS", "MULTIUSO", "ESPONJA", "LA DE ACO", "BOMBRIL",
        "INSETICIDA", "SACO LIXO", "SACO P LIXO", "ALCOOL GEL", "ALCOOL 70",
    ),
    "higiene": (
        "SABONETE", "SHAMPOO", "XAMPU", "CONDICIONADOR", "CREME DENTAL",
        "CR DENTAL", "PASTA DENTAL", "ESCOVA DENTAL", "ESC DENTAL", "FIO DENTAL",
        "ENXAGUANTE", "DESODORANTE", "DESOD", "ABSORVENTE", "BARBEADOR",
        "FRALDA DESC", "FRALDA INF", "FRALDA PAMPERS", "FRALDA HUGGIES",
        "PAPEL HIGIENICO", "PAPEL HIG", "PAP HIG", "PAPEL TOALHA", "PAP TOALHA",
        "GUARDANAPO", "COTONETE",
    ),
    "casa": (
        "PAPEL ALUMINIO", "PAPEL ALUM", "FILME PVC", "FILTRO PAPEL", "DESCARTAVEL",
        "PILHA", "LAMPADA", "FOSFORO", "ISQUEIRO", "CARVAO", "VELA", "SACOLA",
    ),
    "animais": ("RACAO", "AREIA SANITARIA", "AREIA HIG"),
    "farmacia": (
        "DIPIRONA", "PARACETAMOL", "IBUPROFENO", "DORFLEX", "NEOSALDINA",
        "AMOXICILINA", "LOSARTANA", "COMPRIMIDOS", "COMPR", "CPR", "POMADA",
        "CURATIVO", "BAND AID", "PROTETOR SOLAR", "REPELENTE",
    ),
    "restaurante": (
        "REFEICAO", "PRATO FEITO", "BUFFET", "SELF SERVICE", "RODIZIO", "COUVERT",
        "TAXA SERVICO", "TAXA DE SERVICO",
    ),
}  # fmt: skip

_TERMOS = [t for termos in TERMOS_DE_NAO_ALIMENTO.values() for t in termos]
_PADRAO = re.compile(r"\b(" + "|".join(_TERMOS) + r")\b")
# Abaixo disso, uma letra de diferença já confunde com alimento (SACOLA e SACOLE).
TAMANHO_PARA_TOLERAR_ERRO = 7
_PALAVRAS_LONGAS = [
    t for t in _TERMOS if " " not in t and len(t) >= TAMANHO_PARA_TOLERAR_ERRO
]


def _normalizar(descricao: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", descricao).encode("ascii", "ignore")
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", sem_acento.decode().upper()).split())


def _difere_em_ate_uma_letra(palavra: str, termo: str) -> bool:
    if abs(len(palavra) - len(termo)) > 1:
        return False
    i = 0
    while i < min(len(palavra), len(termo)) and palavra[i] == termo[i]:
        i += 1
    return (
        palavra[i + 1 :] == termo[i + 1 :]
        or palavra[i:] == termo[i + 1 :]
        or palavra[i + 1 :] == termo[i:]
    )


def classificar(descricao: str | None) -> bool | None:
    """`False` quando o item não deve ir para a despensa; `None` quando o usuário decide."""
    if not descricao:
        return None
    texto = _normalizar(descricao)
    if _PADRAO.search(texto) or any(
        _difere_em_ate_uma_letra(palavra, termo)
        for palavra in texto.split()
        for termo in _PALAVRAS_LONGAS
    ):
        return False
    return None


def parece_de_mercado(classificacoes: list[bool | None]) -> bool:
    return classificacoes.count(False) * 2 <= len(classificacoes)
