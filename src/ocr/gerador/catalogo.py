import csv
from dataclasses import dataclass
from itertools import pairwise, product
from pathlib import Path

from gerador.esquema import Unidade

ARQUIVO_CATALOGO = Path(__file__).parent / "dados" / "catalogo.csv"
DELIMITADOR_COLUNAS = ";"
SEPARADOR_LISTA = "|"
SUFIXOS_DE_PESAVEIS = ["", "KG", "kg"]
SEM_SUFIXO = [""]


@dataclass(frozen=True)
class Produto:
    nome_normalizado: str
    descricao_impressa: str
    categoria: str
    unidade: Unidade
    preco_min: float
    preco_max: float


def _valores(texto: str) -> list[str]:
    return [valor.strip() for valor in texto.split(SEPARADOR_LISTA) if valor.strip()]


def _opcionais(valores: list[str]) -> list[str]:
    return ["", *valores]


def _com_quilo_minusculo(tamanho: str) -> list[str]:
    if tamanho.endswith("KG"):
        return [tamanho, tamanho[:-2] + "kg"]
    return [tamanho]


def _tamanhos(texto: str) -> list[str]:
    tamanhos = [v for t in _valores(texto) for v in _com_quilo_minusculo(t)]
    return tamanhos or [""]


def _repete_palavra(descricao: str) -> bool:
    palavras = descricao.split()
    return any(a == b for a, b in pairwise(palavras))


def _ordenacoes(abreviacao: str, marca: str, tamanho: str, variante: str):
    return (
        (abreviacao, marca, tamanho, variante),
        (abreviacao, variante, marca, tamanho),
        (abreviacao, marca, variante, tamanho),
    )


def _descricoes(linha: dict[str, str], unidade: Unidade) -> list[str]:
    combinacoes = product(
        _valores(linha["abreviacoes"]),
        _opcionais(_valores(linha["marcas"])),
        _tamanhos(linha["tamanhos"]),
        _opcionais(_valores(linha["variantes"])),
    )
    sufixos = SUFIXOS_DE_PESAVEIS if unidade is Unidade.KG else SEM_SUFIXO
    descricoes = (
        " ".join(parte for parte in (*ordem, sufixo) if parte)
        for combinacao in combinacoes
        for ordem in _ordenacoes(*combinacao)
        for sufixo in sufixos
    )
    return [d for d in dict.fromkeys(descricoes) if not _repete_palavra(d)]


def carregar_catalogo(arquivo: Path = ARQUIVO_CATALOGO) -> list[Produto]:
    with arquivo.open(encoding="utf-8", newline="") as conteudo:
        produtos = []
        for linha in csv.DictReader(conteudo, delimiter=DELIMITADOR_COLUNAS):
            unidade = Unidade(linha["unidade"])
            produtos.extend(
                Produto(
                    nome_normalizado=linha["nome_normalizado"],
                    descricao_impressa=descricao,
                    categoria=linha["categoria"],
                    unidade=unidade,
                    preco_min=float(linha["preco_min"]),
                    preco_max=float(linha["preco_max"]),
                )
                for descricao in _descricoes(linha, unidade)
            )
        return produtos
