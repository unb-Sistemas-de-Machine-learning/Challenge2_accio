import random
from dataclasses import dataclass
from pathlib import Path

import qrcode
from PIL import Image, ImageDraw, ImageFont

from gerador.cupom import Alinhamento, Cupom, Layout, Linha, Qr

PASTA_DE_FONTES = Path(__file__).parent / "fontes"
FAMILIAS_DE_FONTE = {
    "dejavu": ("DejaVuSansMono.ttf", "DejaVuSansMono-Bold.ttf"),
    "fira": ("FiraMono-Regular.ttf", "FiraMono-Bold.ttf"),
}
TAMANHOS_DE_FONTE = range(22, 29)
CONDENSACAO_POR_LAYOUT = {Layout.A: 0.80, Layout.B: 0.80, Layout.C: 0.85}
ENTRELINHA_POR_LAYOUT = {Layout.A: 1.20, Layout.B: 1.05, Layout.C: 1.25}
MARGEM_POR_LAYOUT = {Layout.A: 0.03, Layout.B: 0.02, Layout.C: 0.05}
DISTANCIA_ENTRE_QR_E_TEXTO = 0.02
MARGEM_VERTICAL_EM_LINHAS = 2
COR_DO_PAPEL = 255
COR_DA_TINTA = 20

Regiao = tuple[int, int, int, int]


@dataclass(frozen=True)
class CupomDesenhado:
    imagem: Image.Image
    regioes_sensiveis: tuple[Regiao, ...]


@dataclass(frozen=True)
class _Estilo:
    regular: Path
    negrito: Path
    tamanho: int
    condensacao: float
    entrelinha: float
    margem: int
    largura_do_caractere: float

    def fonte(self, negrito: bool, escala: float) -> ImageFont.FreeTypeFont:
        arquivo = self.negrito if negrito else self.regular
        return ImageFont.truetype(str(arquivo), round(self.tamanho * escala))

    def altura_da_linha(self, escala: float = 1.0) -> int:
        return round(self.tamanho * self.entrelinha * escala)


def _sortear_estilo(rng: random.Random, cupom: Cupom) -> _Estilo:
    regular, negrito = FAMILIAS_DE_FONTE[rng.choice(sorted(FAMILIAS_DE_FONTE))]
    tamanho = rng.choice(TAMANHOS_DE_FONTE)
    fonte = ImageFont.truetype(str(PASTA_DE_FONTES / regular), tamanho)
    condensacao = CONDENSACAO_POR_LAYOUT[cupom.layout]
    largura_do_caractere = fonte.getlength("M") * condensacao
    largura_do_texto = cupom.colunas * largura_do_caractere
    return _Estilo(
        regular=PASTA_DE_FONTES / regular,
        negrito=PASTA_DE_FONTES / negrito,
        tamanho=tamanho,
        condensacao=condensacao,
        entrelinha=ENTRELINHA_POR_LAYOUT[cupom.layout],
        margem=round(MARGEM_POR_LAYOUT[cupom.layout] * largura_do_texto),
        largura_do_caractere=largura_do_caractere,
    )


def _desenhar_texto(linha: Linha, estilo: _Estilo) -> Image.Image:
    fonte = estilo.fonte(linha.negrito, linha.escala)
    largura = max(round(fonte.getlength(linha.texto)), 1)
    altura = estilo.altura_da_linha(linha.escala)
    imagem = Image.new("L", (largura, altura), COR_DO_PAPEL)
    ImageDraw.Draw(imagem).text((0, 0), linha.texto, font=fonte, fill=COR_DA_TINTA)
    largura_condensada = max(round(largura * estilo.condensacao), 1)
    return imagem.resize((largura_condensada, altura), Image.Resampling.LANCZOS)


def _desenhar_qr(conteudo: str, lado: int) -> Image.Image:
    codigo = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    codigo.add_data(conteudo)
    imagem = codigo.make_image(fill_color="black", back_color="white").get_image()
    return imagem.convert("L").resize((lado, lado), Image.Resampling.NEAREST)


class _Folha:
    def __init__(self, largura: int, estilo: _Estilo):
        self.largura = largura
        self.estilo = estilo
        self.pecas: list[tuple[Image.Image, int, int]] = []
        self.regioes_sensiveis: list[Regiao] = []
        self.y = estilo.altura_da_linha() * MARGEM_VERTICAL_EM_LINHAS

    def _colar(self, imagem: Image.Image, x: int, y: int, sensivel: bool) -> None:
        self.pecas.append((imagem, x, y))
        if sensivel:
            self.regioes_sensiveis.append((x, y, x + imagem.width, y + imagem.height))

    def linha(self, linha: Linha) -> None:
        imagem = _desenhar_texto(linha, self.estilo)
        self._colar(imagem, self.estilo.margem, self.y, linha.sensivel)
        self.y += imagem.height

    def qr(self, qr: Qr) -> None:
        area_util = self.largura - 2 * self.estilo.margem
        lado = round(area_util * qr.fracao_da_largura)
        if qr.alinhamento is Alinhamento.CENTRO:
            x_do_qr = (self.largura - lado) // 2
        else:
            x_do_qr = self.estilo.margem
        if qr.visivel:
            self._colar(_desenhar_qr(qr.conteudo, lado), x_do_qr, self.y, False)
        x_do_texto = x_do_qr + lado + round(self.largura * DISTANCIA_ENTRE_QR_E_TEXTO)
        y_do_texto = self.y
        for linha in qr.ao_lado:
            imagem = _desenhar_texto(linha, self.estilo)
            self._colar(imagem, x_do_texto, y_do_texto, linha.sensivel)
            y_do_texto += imagem.height
        respiro = self.estilo.altura_da_linha() // 2
        self.y = max(self.y + lado, y_do_texto) + respiro

    def imagem(self) -> Image.Image:
        altura = self.y + self.estilo.altura_da_linha() * MARGEM_VERTICAL_EM_LINHAS
        folha = Image.new("L", (self.largura, altura), COR_DO_PAPEL)
        for peca, x, y in self.pecas:
            folha.paste(peca, (x, y))
        return folha


def desenhar_cupom(cupom: Cupom, semente: int) -> CupomDesenhado:
    estilo = _sortear_estilo(random.Random(semente), cupom)
    largura = round(cupom.colunas * estilo.largura_do_caractere) + 2 * estilo.margem
    folha = _Folha(largura, estilo)
    for elemento in cupom.elementos:
        if isinstance(elemento, Qr):
            folha.qr(elemento)
        else:
            folha.linha(elemento)
    return CupomDesenhado(
        imagem=folha.imagem(), regioes_sensiveis=tuple(folha.regioes_sensiveis)
    )
