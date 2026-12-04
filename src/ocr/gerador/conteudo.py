import random
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from gerador.catalogo import Produto
from gerador.esquema import ItemNota, Nota, Unidade

MINIMO_DE_ITENS = 3
MAXIMO_DE_ITENS = 30
MEDIA_DE_ITENS_ACIMA_DO_MINIMO = 5
CHANCE_DE_REPETIR_PESAVEL = 0.2
MAXIMO_DE_REPETICOES = 3
QUANTIDADES_EMBALADAS = [1, 2, 3, 4, 6]
PESOS_DAS_QUANTIDADES = [70, 18, 6, 4, 2]
PASSO_DA_BALANCA = Decimal("0.002")
PASSOS_MINIMO_E_MAXIMO = (100, 1500)
CENTAVO = Decimal("0.01")
PRIMEIRO_DIA = date(2025, 1, 1)
DIAS_POSSIVEIS = 700
CODIGOS_DE_UF = ["53", "35", "31", "52", "41"]
TIPOS_DE_MERCADO = ["SUPERMERCADO", "MERCADINHO", "ATACADO", "HIPERMERCADO", "EMPORIO"]
NOMES_DE_MERCADO = [
    "BOM PRECO",
    "DOIS IRMAOS",
    "ESTRELA",
    "VILA NOVA",
    "CENTRAL",
    "PRACA VERDE",
    "SOL NASCENTE",
    "BOA COMPRA",
]


@dataclass(frozen=True)
class ItemImpresso:
    produto: Produto
    quantidade: Decimal
    preco_unitario: Decimal
    preco_total: Decimal


@dataclass(frozen=True)
class NotaImpressa:
    mercado: str
    cnpj: str
    data: date
    itens: tuple[ItemImpresso, ...]
    total: Decimal
    chave_acesso: str

    def rotulo(self) -> Nota:
        return Nota(
            data=self.data,
            itens=[
                ItemNota(
                    descricao=item.produto.descricao_impressa,
                    quantidade=float(item.quantidade),
                    unidade=item.produto.unidade,
                )
                for item in self.itens
            ],
            chave_acesso=self.chave_acesso,
        )


def _digitos(rng: random.Random, quantidade: int) -> str:
    return "".join(str(rng.randrange(10)) for _ in range(quantidade))


def _sortear_cnpj(rng: random.Random) -> str:
    return f"{rng.randint(1, 9)}{_digitos(rng, 7)}0001{_digitos(rng, 2)}"


def _formatar_cnpj(cnpj: str) -> str:
    return f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"


def _sortear_chave_de_acesso(rng: random.Random, cnpj: str, data: date) -> str:
    return (
        rng.choice(CODIGOS_DE_UF)
        + data.strftime("%y%m")
        + cnpj
        + "65001"
        + _digitos(rng, 9)
        + "1"
        + _digitos(rng, 8)
        + _digitos(rng, 1)
    )


def _sortear_quantidade_de_linhas(rng: random.Random) -> int:
    acima_do_minimo = round(rng.expovariate(1 / MEDIA_DE_ITENS_ACIMA_DO_MINIMO))
    return min(MINIMO_DE_ITENS + acima_do_minimo, MAXIMO_DE_ITENS)


def _agrupar_por_produto_base(catalogo: list[Produto]) -> dict[str, list[Produto]]:
    grupos = defaultdict(list)
    for produto in catalogo:
        grupos[produto.nome_normalizado].append(produto)
    return grupos


def _sortear_produtos(
    rng: random.Random, catalogo: list[Produto], quantidade_de_linhas: int
) -> list[Produto]:
    grupos = _agrupar_por_produto_base(catalogo)
    bases = rng.sample(sorted(grupos), k=quantidade_de_linhas)
    produtos = []
    for base in bases:
        produto = rng.choice(grupos[base])
        produtos.append(produto)
        if produto.unidade is Unidade.KG and rng.random() < CHANCE_DE_REPETIR_PESAVEL:
            produtos.extend([produto] * rng.randint(1, MAXIMO_DE_REPETICOES))
    return produtos[:quantidade_de_linhas]


def _sortear_quantidade(rng: random.Random, produto: Produto) -> Decimal:
    if produto.unidade is Unidade.KG:
        return PASSO_DA_BALANCA * rng.randint(*PASSOS_MINIMO_E_MAXIMO)
    return Decimal(rng.choices(QUANTIDADES_EMBALADAS, PESOS_DAS_QUANTIDADES)[0])


def _montar_item(rng: random.Random, produto: Produto) -> ItemImpresso:
    quantidade = _sortear_quantidade(rng, produto)
    preco_unitario = Decimal(str(rng.uniform(produto.preco_min, produto.preco_max)))
    preco_unitario = preco_unitario.quantize(CENTAVO)
    return ItemImpresso(
        produto=produto,
        quantidade=quantidade,
        preco_unitario=preco_unitario,
        preco_total=(quantidade * preco_unitario).quantize(CENTAVO),
    )


def gerar_nota(semente: int, catalogo: list[Produto]) -> NotaImpressa:
    rng = random.Random(semente)
    quantidade_de_linhas = _sortear_quantidade_de_linhas(rng)
    itens = tuple(
        _montar_item(rng, produto)
        for produto in _sortear_produtos(rng, catalogo, quantidade_de_linhas)
    )
    cnpj = _sortear_cnpj(rng)
    data = PRIMEIRO_DIA + timedelta(days=rng.randrange(DIAS_POSSIVEIS))
    return NotaImpressa(
        mercado=f"{rng.choice(TIPOS_DE_MERCADO)} {rng.choice(NOMES_DE_MERCADO)} LTDA",
        cnpj=_formatar_cnpj(cnpj),
        data=data,
        itens=itens,
        total=sum((item.preco_total for item in itens), Decimal(0)),
        chave_acesso=_sortear_chave_de_acesso(rng, cnpj, data),
    )
