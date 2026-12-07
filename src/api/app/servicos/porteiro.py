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
        "ENXAGUANTE", "DESODORANTE", "DESOD", "ABSORVENTE", "FRALDA", "BARBEADOR",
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

_PADRAO = re.compile(
    r"\b("
    + "|".join(t for termos in TERMOS_DE_NAO_ALIMENTO.values() for t in termos)
    + r")\b"
)


def _normalizar(descricao: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", descricao).encode("ascii", "ignore")
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", sem_acento.decode().upper()).split())


def classificar(descricao: str | None) -> bool | None:
    """`False` quando o item não deve ir para a despensa; `None` quando o usuário decide."""
    if descricao and _PADRAO.search(_normalizar(descricao)):
        return False
    return None


def parece_de_mercado(classificacoes: list[bool | None]) -> bool:
    return classificacoes.count(False) * 2 <= len(classificacoes)
