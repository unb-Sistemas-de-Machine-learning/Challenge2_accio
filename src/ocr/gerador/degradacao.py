import io
import math

import numpy as np
from PIL import Image, ImageFilter

from gerador.desenho import CupomDesenhado, Regiao

LARGURA_DA_FOTO = 900
ALTURA_MINIMA_DA_FOTO = 1600
FRACAO_DA_LARGURA_DO_PAPEL = (0.62, 0.88)
DESLOCAMENTO_HORIZONTAL_MAXIMO = 0.05
CHANCE_DE_BORRAR_CPF = 0.5
RAIO_DO_BORRAO = 0.6
FORCA_DA_TINTA = (0.55, 0.95)
IRREGULARIDADE_DA_TINTA = (0.10, 0.50)
FALHAS_DA_TINTA = (0.0, 0.03)
TONS_DO_PAPEL = ((255, 255, 255), (252, 250, 242), (249, 245, 232), (253, 252, 247))
COR_DA_TINTA = (30, 30, 36)
QUANTIDADE_DE_DOBRAS = (1, 3)
QUANTIDADE_DE_AMASSADOS = (0, 3)
SOMBRA_SUPERIOR = (0.15, 0.65)
ALTURA_DA_SOMBRA_SUPERIOR = 0.25
CALOR_DA_LUZ = (0.0, 0.10)
ANGULO_MAXIMO_EM_GRAUS = 2.5
INCLINACAO_MAXIMA = 0.02
DESFOQUE = (0.4, 1.3)
RUIDO_DO_SENSOR = (2.0, 6.0)
QUALIDADE_JPEG = (55, 90)


def _ruido_suave(rng: np.random.Generator, altura: int, largura: int, celula: int):
    celulas = rng.random((max(altura // celula, 2), max(largura // celula, 2)))
    imagem = Image.fromarray(celulas.astype(np.float32))
    return np.asarray(imagem.resize((largura, altura), Image.Resampling.BICUBIC))


def _borrar_regioes(cinza: Image.Image, regioes: tuple[Regiao, ...]) -> Image.Image:
    resultado = cinza.copy()
    for x0, y0, x1, y1 in regioes:
        raio = (y1 - y0) * RAIO_DO_BORRAO
        recorte = resultado.crop((x0, y0, x1, y1)).filter(
            ImageFilter.GaussianBlur(raio)
        )
        resultado.paste(recorte, (x0, y0))
    return resultado


def _desbotar_tinta(rng: np.random.Generator, cinza: Image.Image) -> np.ndarray:
    tinta = 1 - np.asarray(cinza, dtype=np.float32) / 255
    altura, largura = tinta.shape
    forca = rng.uniform(*FORCA_DA_TINTA)
    irregularidade = rng.uniform(*IRREGULARIDADE_DA_TINTA)
    desigual = 1 - irregularidade * _ruido_suave(rng, altura, largura, 60)
    sem_falha = rng.random(tinta.shape) >= rng.uniform(*FALHAS_DA_TINTA)
    return tinta * forca * desigual * sem_falha


def _sombra_de_dobras(rng: np.random.Generator, altura: int, largura: int):
    y, x = np.mgrid[0:altura, 0:largura].astype(np.float32)
    fator = np.ones((altura, largura), dtype=np.float32)
    for _ in range(rng.integers(QUANTIDADE_DE_DOBRAS[0], QUANTIDADE_DE_DOBRAS[1] + 1)):
        distancia = (y - rng.uniform(0.15, 0.9) * altura) - rng.uniform(-0.02, 0.02) * (
            x - largura / 2
        )
        espessura = rng.uniform(2, 6)
        profundidade = rng.uniform(0.08, 0.30)
        fator -= profundidade * np.exp(-((distancia / espessura) ** 2))
        fator += (
            0.4
            * profundidade
            * np.exp(-(((distancia - 3 * espessura) / (2 * espessura)) ** 2))
        )
    for _ in range(
        rng.integers(QUANTIDADE_DE_AMASSADOS[0], QUANTIDADE_DE_AMASSADOS[1] + 1)
    ):
        angulo = rng.uniform(0.4, 1.2) * rng.choice([-1, 1])
        x0, y0 = rng.uniform(0, largura), rng.uniform(0, altura)
        distancia = (x - x0) * math.sin(angulo) - (y - y0) * math.cos(angulo)
        ao_longo = (x - x0) * math.cos(angulo) + (y - y0) * math.sin(angulo)
        comprimento = rng.uniform(0.2, 0.6) * largura
        dentro = np.exp(-((ao_longo / comprimento) ** 4))
        espessura = rng.uniform(1.5, 4)
        fator -= (
            rng.uniform(0.05, 0.20) * dentro * np.exp(-((distancia / espessura) ** 2))
        )
    return fator


def _luz_do_papel(rng: np.random.Generator, altura: int, largura: int) -> np.ndarray:
    y = np.arange(altura, dtype=np.float32)[:, None]
    transicao = np.clip(1 - y / (altura * ALTURA_DA_SOMBRA_SUPERIOR), 0, 1) ** 2
    sombra = 1 - rng.uniform(*SOMBRA_SUPERIOR) * transicao
    calor = rng.uniform(*CALOR_DA_LUZ)
    cor = np.array([1.0, 1 - 0.4 * calor, 1 - calor], dtype=np.float32)
    return (
        sombra[:, :, None] * cor[None, None, :] * np.ones((1, largura, 1), np.float32)
    )


def _montar_papel(
    rng: np.random.Generator, cupom: CupomDesenhado, borrar_cpf: bool
) -> Image.Image:
    cinza = cupom.imagem
    if borrar_cpf:
        cinza = _borrar_regioes(cinza, cupom.regioes_sensiveis)
    tinta = _desbotar_tinta(rng, cinza)[:, :, None]
    altura, largura = tinta.shape[:2]
    papel = np.array(TONS_DO_PAPEL[rng.integers(len(TONS_DO_PAPEL))], dtype=np.float32)
    rgb = papel * (1 - tinta) + np.array(COR_DA_TINTA, dtype=np.float32) * tinta
    rgb *= _sombra_de_dobras(rng, altura, largura)[:, :, None]
    rgb *= _luz_do_papel(rng, altura, largura)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))


def _fundo(rng: np.random.Generator, altura: int, largura: int) -> np.ndarray:
    y, x = np.mgrid[0:altura, 0:largura].astype(np.float32)
    claridade = 38 + 22 * _ruido_suave(rng, altura, largura, 90)
    trama = 7 * np.sin(x * 0.8) * np.sin(y * 0.8)
    fino = rng.normal(0, 4, (altura, largura))
    cinza = np.clip(claridade + trama + fino, 0, 255)
    return cinza[:, :, None] * np.array([1.0, 0.97, 0.95], dtype=np.float32)


def _coeficientes_de_perspectiva(destino, origem) -> np.ndarray:
    linhas = []
    for (x, y), (u, v) in zip(destino, origem, strict=True):
        linhas.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        linhas.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    return np.linalg.solve(np.array(linhas, float), np.array(origem, float).reshape(8))


def _quadrilatero_de_origem(rng: np.random.Generator, largura: int, altura: int):
    angulo = math.radians(rng.uniform(-ANGULO_MAXIMO_EM_GRAUS, ANGULO_MAXIMO_EM_GRAUS))
    cx, cy = largura / 2, altura / 2
    pontos = []
    for x, y in ((0, 0), (largura, 0), (largura, altura), (0, altura)):
        rx = cx + (x - cx) * math.cos(angulo) - (y - cy) * math.sin(angulo)
        ry = cy + (x - cx) * math.sin(angulo) + (y - cy) * math.cos(angulo)
        pontos.append(
            (
                rx + rng.uniform(-INCLINACAO_MAXIMA, INCLINACAO_MAXIMA) * largura,
                ry + rng.uniform(-INCLINACAO_MAXIMA, INCLINACAO_MAXIMA) * largura,
            )
        )
    return pontos


def _posicionar_papel(
    rng: np.random.Generator, papel: Image.Image
) -> tuple[Image.Image, int]:
    largura_do_papel = round(rng.uniform(*FRACAO_DA_LARGURA_DO_PAPEL) * LARGURA_DA_FOTO)
    altura_do_papel = round(papel.height * largura_do_papel / papel.width)
    papel = papel.resize((largura_do_papel, altura_do_papel), Image.Resampling.LANCZOS)
    altura_da_foto = max(ALTURA_MINIMA_DA_FOTO, round(altura_do_papel * 1.12))
    x = (LARGURA_DA_FOTO - largura_do_papel) // 2 + round(
        rng.uniform(-1, 1) * DESLOCAMENTO_HORIZONTAL_MAXIMO * LARGURA_DA_FOTO
    )
    y = round((altura_da_foto - altura_do_papel) * rng.uniform(0.3, 0.7))
    camada = Image.new("RGBA", (LARGURA_DA_FOTO, altura_da_foto), (0, 0, 0, 0))
    camada.paste(papel, (x, y))
    quadrilatero = _quadrilatero_de_origem(rng, LARGURA_DA_FOTO, altura_da_foto)
    cantos = [
        (0, 0),
        (LARGURA_DA_FOTO, 0),
        (LARGURA_DA_FOTO, altura_da_foto),
        (0, altura_da_foto),
    ]
    camada = camada.transform(
        camada.size,
        Image.Transform.PERSPECTIVE,
        _coeficientes_de_perspectiva(cantos, quadrilatero),
        Image.Resampling.BICUBIC,
    )
    return camada, altura_da_foto


def _compor_foto(
    rng: np.random.Generator, camada: Image.Image, altura: int
) -> np.ndarray:
    fundo = Image.fromarray(
        np.clip(_fundo(rng, altura, LARGURA_DA_FOTO), 0, 255).astype(np.uint8)
    )
    foto = np.asarray(
        Image.alpha_composite(fundo.convert("RGBA"), camada).convert("RGB"), np.float32
    )
    iluminacao = 0.85 + 0.25 * _ruido_suave(rng, altura, LARGURA_DA_FOTO, 300)
    return foto * iluminacao[:, :, None]


def _camera(rng: np.random.Generator, foto: np.ndarray) -> Image.Image:
    imagem = Image.fromarray(np.clip(foto, 0, 255).astype(np.uint8))
    imagem = imagem.filter(ImageFilter.GaussianBlur(rng.uniform(*DESFOQUE)))
    ruido = rng.normal(0, rng.uniform(*RUIDO_DO_SENSOR), foto.shape).astype(np.float32)
    imagem = Image.fromarray(
        np.clip(np.asarray(imagem, np.float32) + ruido, 0, 255).astype(np.uint8)
    )
    memoria = io.BytesIO()
    imagem.save(memoria, format="JPEG", quality=int(rng.integers(*QUALIDADE_JPEG)))
    memoria.seek(0)
    return Image.open(memoria).convert("RGB")


def degradar(cupom: CupomDesenhado, semente: int) -> Image.Image:
    rng = np.random.default_rng(semente)
    borrar_cpf = rng.random() < CHANCE_DE_BORRAR_CPF
    papel = _montar_papel(rng, cupom, borrar_cpf)
    camada, altura = _posicionar_papel(rng, papel)
    return _camera(rng, _compor_foto(rng, camada, altura))
