import random
import textwrap
import zlib
from dataclasses import dataclass
from datetime import datetime, time
from decimal import Decimal
from enum import StrEnum

from gerador.conteudo import ItemImpresso, NotaImpressa
from gerador.esquema import Unidade


class Layout(StrEnum):
    A = "A"
    B = "B"
    C = "C"


class Alinhamento(StrEnum):
    ESQUERDA = "esquerda"
    CENTRO = "centro"


COLUNAS_POR_LAYOUT = {Layout.A: 60, Layout.B: 64, Layout.C: 64}
ESCALA_DO_TOTAL_EM_DESTAQUE = 1.5
ESCALA_AO_LADO_DO_QR = 0.55
FRACAO_DO_QR = {Layout.A: 0.30, Layout.B: 0.30, Layout.C: 0.20}
CHANCE_DE_QR_VISIVEL_NO_B = 0.5
LARGURA_DA_DESCRICAO_NO_C = 42
CENTAVO = Decimal("0.01")
TROCA_DE_SEPARADORES = str.maketrans(",.", ".,")

CIDADES_POR_UF = {
    "53": ("BRASILIA", "DF"),
    "35": ("SAO PAULO", "SP"),
    "31": ("BELO HORIZONTE", "MG"),
    "52": ("GOIANIA", "GO"),
    "41": ("CURITIBA", "PR"),
}
LOGRADOUROS = [
    "RUA DAS FLORES",
    "AV CENTRAL",
    "QUADRA 12 CONJUNTO B",
    "RUA SAO JOSE",
    "AV DAS NACOES",
]
OPERADORES = ["MARIA", "JOAO", "ANA", "CARLOS", "JULIA", "PEDRO"]
FORMAS_DE_PAGAMENTO = ["CARTAO DE DEBITO", "CARTAO DE CREDITO", "PIX", "DINHEIRO"]
BANDEIRAS = ["VISA", "MASTERCARD", "ELO"]
REDES = ["REDE", "CIELO", "STONE", "GETNET"]


@dataclass(frozen=True)
class Linha:
    texto: str = ""
    negrito: bool = False
    escala: float = 1.0
    sensivel: bool = False


@dataclass(frozen=True)
class Qr:
    conteudo: str
    alinhamento: Alinhamento
    fracao_da_largura: float
    ao_lado: tuple[Linha, ...] = ()
    visivel: bool = True


Elemento = Linha | Qr


@dataclass(frozen=True)
class Cupom:
    layout: Layout
    colunas: int
    elementos: tuple[Elemento, ...]


@dataclass(frozen=True)
class DadosDoCupom:
    hora: time
    logradouro: str
    cidade: str
    uf: str
    cep: str
    telefone: str
    inscricao_estadual: str
    loja: int
    pdv: int
    sequencia: int
    operador: str
    cpf: str
    forma_de_pagamento: str
    bandeira: str
    rede: str
    final_do_cartao: str
    nsu: str
    autorizacao: str
    numero_nfce: str
    serie: str
    protocolo: str
    codigo_interno: str
    aliquota_federal: Decimal
    aliquota_estadual: Decimal
    hash_qr: str

    @property
    def pago_com_cartao(self) -> bool:
        return self.forma_de_pagamento.startswith("CARTAO")

    @property
    def url_consulta(self) -> str:
        return f"www.sefaz.{self.uf.lower()}.gov.br/nfce/consulta"


def _digitos(rng: random.Random, quantidade: int) -> str:
    return "".join(str(rng.randrange(10)) for _ in range(quantidade))


def _sortear_dados(rng: random.Random, nota: NotaImpressa) -> DadosDoCupom:
    cidade, uf = CIDADES_POR_UF[nota.chave_acesso[:2]]
    return DadosDoCupom(
        hora=time(rng.randint(7, 21), rng.randrange(60), rng.randrange(60)),
        logradouro=f"{rng.choice(LOGRADOUROS)} {rng.randint(1, 2000)}",
        cidade=cidade,
        uf=uf,
        cep=f"{_digitos(rng, 5)}-{_digitos(rng, 3)}",
        telefone=f"({_digitos(rng, 2)}) {_digitos(rng, 4)}-{_digitos(rng, 4)}",
        inscricao_estadual=_digitos(rng, 11),
        loja=rng.randint(1, 99),
        pdv=rng.randint(1, 40),
        sequencia=rng.randint(1, 99999),
        operador=rng.choice(OPERADORES),
        cpf=_digitos(rng, 11),
        forma_de_pagamento=rng.choice(FORMAS_DE_PAGAMENTO),
        bandeira=rng.choice(BANDEIRAS),
        rede=rng.choice(REDES),
        final_do_cartao=_digitos(rng, 4),
        nsu=_digitos(rng, 9),
        autorizacao=_digitos(rng, 6),
        numero_nfce=nota.chave_acesso[25:34],
        serie=nota.chave_acesso[22:25],
        protocolo=_digitos(rng, 15),
        codigo_interno=_digitos(rng, 8),
        aliquota_federal=Decimal(rng.randint(40, 90)) / 1000,
        aliquota_estadual=Decimal(rng.randint(80, 140)) / 1000,
        hash_qr="".join(rng.choice("0123456789ABCDEF") for _ in range(40)),
    )


def formatar_numero(valor: Decimal, casas: int) -> str:
    return f"{valor:,.{casas}f}".translate(TROCA_DE_SEPARADORES)


def _centralizar(texto: str, colunas: int) -> str:
    return texto.center(colunas).rstrip()


def _dois_lados(esquerda: str, direita: str, colunas: int) -> str:
    espaco = max(colunas - len(esquerda) - len(direita), 1)
    return esquerda + " " * espaco + direita


def _espalhar(partes: list[str], colunas: int) -> str:
    espaco = max((colunas - sum(map(len, partes))) // (len(partes) - 1), 1)
    return (" " * espaco).join(partes)


def _paragrafo(texto: str, colunas: int, **estilo) -> list[Linha]:
    return [Linha(parte, **estilo) for parte in textwrap.wrap(texto, colunas)]


def _agrupar_chave(chave: str) -> str:
    return " ".join(chave[i : i + 4] for i in range(0, len(chave), 4))


def _cpf_formatado(cpf: str) -> str:
    return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"


def _cnpj_sem_pontuacao(cnpj: str) -> str:
    return "".join(c for c in cnpj if c.isdigit())


def _eh_pesavel(item: ItemImpresso) -> bool:
    return item.produto.unidade is Unidade.KG


def _codigo_do_produto(item: ItemImpresso) -> str:
    semente = zlib.crc32(item.produto.descricao_impressa.encode())
    if _eh_pesavel(item):
        return f"{semente % 10**5:05d}"
    return f"789{semente % 10**10:010d}"


def _descricao_com_prefixo(prefixo: str, descricao: str, colunas: int) -> list[Linha]:
    largura = colunas - len(prefixo)
    partes = textwrap.wrap(descricao, largura) or [""]
    recuo = " " * len(prefixo)
    return [Linha(prefixo + partes[0]), *(Linha(recuo + p) for p in partes[1:])]


def _total_de_tributos(nota: NotaImpressa, dados: DadosDoCupom) -> Decimal:
    return (nota.total * (dados.aliquota_federal + dados.aliquota_estadual)).quantize(
        CENTAVO
    )


def _momento(nota: NotaImpressa, dados: DadosDoCupom) -> datetime:
    return datetime.combine(nota.data, dados.hora)


def _conteudo_do_qr(nota: NotaImpressa, dados: DadosDoCupom) -> str:
    return f"https://{dados.url_consulta}?p={nota.chave_acesso}|2|1|1|{dados.hash_qr}"


def _item_a(sequencia: int, item: ItemImpresso, colunas: int) -> list[Linha]:
    unidade = "Kg" if _eh_pesavel(item) else item.produto.unidade.value
    prefixo = f"{sequencia:03d} {_codigo_do_produto(item):>13} "
    valores = (
        f"    {formatar_numero(item.quantidade, 3)} {unidade} x "
        f"{formatar_numero(item.preco_unitario, 2):>14}"
    )
    return [
        *_descricao_com_prefixo(prefixo, item.produto.descricao_impressa, colunas),
        Linha(_dois_lados(valores, formatar_numero(item.preco_total, 2), colunas)),
    ]


def _compor_a(nota: NotaImpressa, dados: DadosDoCupom, colunas: int) -> list[Elemento]:
    separador = Linha("-" * colunas)
    momento = _momento(nota, dados)
    total = formatar_numero(nota.total, 2)
    tributos = _total_de_tributos(nota, dados)
    elementos: list[Elemento] = [
        Linha(nota.mercado),
        Linha(dados.logradouro),
        Linha(f"{dados.cidade} - {dados.uf}"),
        Linha(f"CNPJ {nota.cnpj} IE {dados.inscricao_estadual}"),
        Linha(f"Telefone: {dados.telefone} DATA: {momento:%d/%m/%Y - %H:%M:%S}"),
        Linha(
            _espalhar(
                [f"LOJA={dados.loja}", f"PDV={dados.pdv}", f"Seq={dados.sequencia}"],
                colunas,
            )
        ),
        Linha(),
        separador,
        Linha(_centralizar("DOCUMENTO AUXILIAR", colunas)),
        Linha(_centralizar("DA NOTA FISCAL DE CONSUMIDOR ELETRONICA", colunas)),
        separador,
        Linha("ITEM|COD|DESC|QTDE|UN|VL. UNIT|VL. TOTAL R$"),
        separador,
    ]
    for sequencia, item in enumerate(nota.itens, start=1):
        elementos.extend(_item_a(sequencia, item, colunas))
    elementos += [
        separador,
        Linha(_dois_lados("QTD. TOTAL DE ITENS", str(len(nota.itens)), colunas)),
        Linha(_dois_lados("VALOR TOTAL R$", total, colunas)),
        Linha(_dois_lados("VALOR A PAGAR R$", total, colunas), negrito=True),
        Linha(_dois_lados("FORMA DE PAGAMENTO", "VALOR PAGO", colunas)),
        Linha(_dois_lados(dados.forma_de_pagamento, total, colunas)),
        separador,
        Linha("Consulte pela Chave de Acesso em:", negrito=True),
        Linha(_centralizar(dados.url_consulta, colunas)),
        Linha(_centralizar(_agrupar_chave(nota.chave_acesso), colunas)),
        Qr(
            conteudo=_conteudo_do_qr(nota, dados),
            alinhamento=Alinhamento.ESQUERDA,
            fracao_da_largura=FRACAO_DO_QR[Layout.A],
            ao_lado=(
                Linha(
                    f"CONSUMIDOR - CPF:{dados.cpf}",
                    escala=ESCALA_AO_LADO_DO_QR,
                    sensivel=True,
                ),
                Linha(
                    f"NFC-e n. {dados.numero_nfce} Serie {dados.serie} "
                    f"{momento:%d/%m/%Y %H:%M:%S}",
                    escala=ESCALA_AO_LADO_DO_QR,
                ),
                Linha(
                    f"Protocolo de Autorizacao:{dados.protocolo}",
                    escala=ESCALA_AO_LADO_DO_QR,
                ),
                Linha(
                    f"Data de Autorizacao:{momento:%d/%m/%Y %H:%M:%S}",
                    escala=ESCALA_AO_LADO_DO_QR,
                ),
            ),
        ),
        Linha(f"Cod {dados.codigo_interno}"),
        *_paragrafo(f"PROCON: 151 - End: {dados.logradouro} {dados.cidade}", colunas),
        *_paragrafo(
            "Tributos Totais Incidentes (Lei Federal 12.741/2012):"
            f"R${formatar_numero(tributos, 2)}",
            colunas,
        ),
        Linha("Fonte:IBPT"),
        separador,
        Linha(
            f"Lj:{dados.loja} Cx:{dados.pdv} Operador:{dados.operador} "
            f"COO:{dados.sequencia}"
        ),
    ]
    if dados.pago_com_cartao:
        elementos += [
            separador,
            Linha(f"Via Cliente - {dados.forma_de_pagamento}"),
            Linha(f"VALOR: {total} Bandeira: {dados.bandeira}"),
            Linha(f"Card: ************{dados.final_do_cartao} NSU: {dados.nsu}"),
            Linha(f"Rede: {dados.rede}"),
            Linha(f"CHIP/{dados.bandeira}"),
            Linha(f"AUTORIZACAO:{dados.autorizacao} DATA NSU:{momento:%d/%m/%Y}"),
        ]
    return elementos


def _item_b(
    sequencia: int, item: ItemImpresso, dados: DadosDoCupom, colunas: int
) -> list[Linha]:
    pesavel = _eh_pesavel(item)
    quantidade = formatar_numero(item.quantidade, 3 if pesavel else 0)
    unidade = "kg" if pesavel else item.produto.unidade.value
    tributo = (
        item.preco_total * (dados.aliquota_federal + dados.aliquota_estadual)
    ).quantize(CENTAVO)
    prefixo = f"{sequencia:03d} {_codigo_do_produto(item)} "
    valores = (
        f"{quantidade:<15}{unidade:<6}X {formatar_numero(item.preco_unitario, 2):>8}"
        f" ({formatar_numero(tributo, 2):>6})"
    )
    return [
        *_descricao_com_prefixo(prefixo, item.produto.descricao_impressa, colunas),
        Linha(_dois_lados(valores, formatar_numero(item.preco_total, 2), colunas)),
    ]


def _compor_b(
    nota: NotaImpressa, dados: DadosDoCupom, colunas: int, qr_visivel: bool
) -> list[Elemento]:
    separador = Linha("-" * colunas)
    momento = _momento(nota, dados)
    total = formatar_numero(nota.total, 2)
    tributos = _total_de_tributos(nota, dados)
    federal = (nota.total * dados.aliquota_federal).quantize(CENTAVO)
    colunas_em_destaque = int(colunas / ESCALA_DO_TOTAL_EM_DESTAQUE)
    elementos: list[Elemento] = [
        Linha(_centralizar(nota.mercado, colunas), negrito=True),
        Linha(_centralizar(nota.mercado, colunas)),
        Linha(_centralizar(dados.logradouro, colunas)),
        Linha(_centralizar(f"{dados.cidade}-{dados.uf} {dados.cep}", colunas)),
        Linha(
            _centralizar(
                f"CNPJ: {nota.cnpj} IE: {dados.inscricao_estadual} IM: {dados.loja}",
                colunas,
            )
        ),
        separador,
        Linha(_centralizar("DANFE NFC-e Documento Auxiliar de", colunas), negrito=True),
        Linha(
            _centralizar("Nota Fiscal de Consumidor Eletronico", colunas), negrito=True
        ),
        separador,
        Linha(
            _espalhar(
                [
                    f"{momento:%d/%m/%Y %H:%M:%S}",
                    f"Lj:{dados.loja}",
                    f"Cx:{dados.pdv}",
                    f"Seq:{dados.sequencia}",
                ],
                colunas,
            )
        ),
        Linha(_dois_lados(f"Oper.:{dados.pdv}-{dados.operador}", "Vend.:0", colunas)),
        separador,
        Linha("Item Codigo Descricao Qtde. Unid. Vl.unit. (Vl.Tr) Valor total"),
    ]
    for sequencia, item in enumerate(nota.itens, start=1):
        elementos.extend(_item_b(sequencia, item, dados, colunas))
    elementos += [
        separador,
        Linha(
            _dois_lados("VALOR TOTAL:", total, colunas_em_destaque),
            negrito=True,
            escala=ESCALA_DO_TOTAL_EM_DESTAQUE,
        ),
        Linha(_dois_lados(dados.forma_de_pagamento, total, colunas)),
        *_paragrafo(
            "Valor aprox. dos trib. (Lei Federal 12.741/2012) "
            f"R${formatar_numero(tributos, 2)}",
            colunas,
        ),
        *_paragrafo(
            f"Trib. aprox.: Federal R${formatar_numero(federal, 2)} Estadual "
            f"R${formatar_numero(tributos - federal, 2)} Municipal R$0,00",
            colunas,
        ),
        Linha("Fonte: IBPT"),
        separador,
        Linha(_centralizar("OBRIGADO VOLTE SEMPRE !!!", colunas)),
        separador,
        Linha(
            _centralizar("CHAVE DE ACESSO", colunas_em_destaque),
            negrito=True,
            escala=ESCALA_DO_TOTAL_EM_DESTAQUE,
        ),
        Linha(_centralizar(_agrupar_chave(nota.chave_acesso), colunas)),
        Linha(),
        Qr(
            conteudo=_conteudo_do_qr(nota, dados),
            alinhamento=Alinhamento.ESQUERDA,
            fracao_da_largura=FRACAO_DO_QR[Layout.B],
            visivel=qr_visivel,
            ao_lado=(
                Linha(
                    f"CONSUMIDOR - CPF {_cpf_formatado(dados.cpf)}",
                    negrito=True,
                    escala=ESCALA_AO_LADO_DO_QR,
                    sensivel=True,
                ),
                Linha(
                    f"NFCe-n: {dados.numero_nfce} Serie: {dados.serie}",
                    escala=ESCALA_AO_LADO_DO_QR,
                ),
                Linha(
                    f"Emissao: {momento:%d/%m/%Y %H:%M:%S}",
                    escala=ESCALA_AO_LADO_DO_QR,
                ),
                Linha("Via Consumidor", escala=ESCALA_AO_LADO_DO_QR),
                Linha(
                    f"Prot. Autorizacao: {dados.protocolo}",
                    negrito=True,
                    escala=ESCALA_AO_LADO_DO_QR,
                ),
                Linha(
                    f"Dat. Autorizacao: {momento:%d/%m/%Y %H:%M:%S}",
                    negrito=True,
                    escala=ESCALA_AO_LADO_DO_QR,
                ),
            ),
        ),
        Linha(),
        Linha(f"Consulte Chave de Acesso {dados.url_consulta}"),
    ]
    if dados.pago_com_cartao:
        elementos += [
            Linha(),
            Linha(_centralizar(nota.mercado, colunas)),
            Linha(_centralizar(nota.cnpj, colunas)),
            Linha(),
            Linha(_centralizar(f"{dados.rede} - Via CLIENTE", colunas)),
            Linha(_centralizar(dados.bandeira, colunas)),
            Linha(_centralizar(f"{dados.forma_de_pagamento}-NFC", colunas)),
            Linha(
                _espalhar(
                    [
                        f"************{dados.final_do_cartao}",
                        f"{momento:%d/%m/%y}",
                        f"{momento:%H:%M}",
                    ],
                    colunas,
                )
            ),
            Linha(_dois_lados(f"SC:{dados.loja}", f"AUT:{dados.autorizacao}", colunas)),
            Linha(_dois_lados(f"DOC:{dados.nsu}", "ONL-NFC", colunas)),
            Linha(_dois_lados("TOTAL", f"R$ {total}", colunas)),
            Linha(),
            Linha(_centralizar("Autorizacao sem senha", colunas)),
        ]
    return elementos


def _item_c(sequencia: int, item: ItemImpresso, colunas: int) -> list[Linha]:
    partes = textwrap.wrap(item.produto.descricao_impressa, LARGURA_DA_DESCRICAO_NO_C)
    continuacao = " ".join(partes[1:])
    valores = (
        f"{formatar_numero(item.quantidade, 3)}"
        f"{item.produto.unidade.value.capitalize()}   "
        f"{formatar_numero(item.preco_unitario, 2):>8}   "
        f"{formatar_numero(item.preco_total, 2):>8}"
    )
    codigo = _codigo_do_produto(item).zfill(13)
    return [
        Linha(f"{sequencia:02d} {codigo} {partes[0]}"),
        Linha(_dois_lados(continuacao, valores, colunas - 4)),
    ]


def _compor_c(nota: NotaImpressa, dados: DadosDoCupom, colunas: int) -> list[Elemento]:
    momento = _momento(nota, dados)
    total = formatar_numero(nota.total, 2)
    tributos = _total_de_tributos(nota, dados)
    federal = (nota.total * dados.aliquota_federal).quantize(CENTAVO)
    percentual = formatar_numero(tributos / nota.total * 100, 2)
    elementos: list[Elemento] = [
        *_paragrafo(
            f"CNPJ: {_cnpj_sem_pontuacao(nota.cnpj)} - {nota.mercado}", colunas
        ),
        Linha(_centralizar(f"IE: {dados.inscricao_estadual}", colunas)),
        Linha(_centralizar(dados.logradouro, colunas)),
        Linha(_centralizar(f"{dados.cidade} - {dados.uf}", colunas)),
        Linha(_centralizar(f"Fone: {dados.telefone}", colunas)),
        Linha(),
        Linha(_centralizar("DOCUMENTO AUXILIAR DE NOTA FISCAL DE CONSUMIDOR", colunas)),
        Linha(f"CPF/CNPJ do Consumidor: {dados.cpf}", sensivel=True),
        Linha(_centralizar("#|COD| DESC| QTD| UN| VL UN R$| VL ITEM R$", colunas)),
    ]
    for sequencia, item in enumerate(nota.itens, start=1):
        elementos.extend(_item_c(sequencia, item, colunas))
    elementos += [
        Linha(),
        Linha(_dois_lados("Qtde. Total de Itens:", str(len(nota.itens)), colunas)),
        Linha(_dois_lados("TOTAL R$", total, colunas)),
        Linha(_dois_lados(dados.forma_de_pagamento, total, colunas)),
        Linha(
            f"Caixa/Serie:{dados.serie} Num.NFCe:{dados.numero_nfce} "
            f"Emis:{momento:%d/%m/%Y %H:%M:%S}"
        ),
        Linha(),
        Linha(_centralizar("Consulte pela Chave de Acesso em", colunas)),
        Linha(_centralizar(dados.url_consulta, colunas)),
        Linha(_centralizar(_agrupar_chave(nota.chave_acesso), colunas)),
        Qr(
            conteudo=_conteudo_do_qr(nota, dados),
            alinhamento=Alinhamento.CENTRO,
            fracao_da_largura=FRACAO_DO_QR[Layout.C],
        ),
        Linha(),
        Linha(f"Prot. Autor.:{dados.protocolo}  {momento.isoformat()}-03:00"),
        Linha(),
        Linha(_centralizar("Informacoes de Interesse do Contribuinte", colunas)),
        Linha(),
        Linha(
            f"{momento:%d/%m/%Y %H:%M:%S} - RV: {dados.sequencia} - PDV: {dados.pdv}"
        ),
        Linha(f"OPR: {dados.operador}"),
        Linha("** Dados Identificacao: **"),
        Linha(f"Dados Consumidor: {dados.cpf}", sensivel=True),
        Linha(
            f"Valor Total Aprox. dos Tributos:R$ {formatar_numero(tributos, 2)}"
            f"({percentual}%)"
        ),
        *_paragrafo(
            f"Federais: R$ {formatar_numero(federal, 2)} Estaduais: R$ "
            f"{formatar_numero(tributos - federal, 2)} Municipais: R$ 0,00",
            colunas,
        ),
        Linha("Fonte: IBPT"),
    ]
    return elementos


def compor_cupom(nota: NotaImpressa, layout: Layout, semente: int) -> Cupom:
    rng = random.Random(semente)
    dados = _sortear_dados(rng, nota)
    colunas = COLUNAS_POR_LAYOUT[layout]
    if layout is Layout.A:
        elementos = _compor_a(nota, dados, colunas)
    elif layout is Layout.B:
        qr_visivel = rng.random() < CHANCE_DE_QR_VISIVEL_NO_B
        elementos = _compor_b(nota, dados, colunas, qr_visivel)
    else:
        elementos = _compor_c(nota, dados, colunas)
    return Cupom(layout=layout, colunas=colunas, elementos=tuple(elementos))
