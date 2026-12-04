import random
from dataclasses import dataclass

Faixa = tuple[float, float]


@dataclass(frozen=True)
class Perfil:
    nome: str
    fracao_da_largura_do_papel: Faixa
    angulo_maximo_em_graus: float
    inclinacao_maxima: float
    forca_da_tinta: Faixa
    irregularidade_da_tinta: Faixa
    falhas_da_tinta: Faixa
    quantidade_de_dobras: tuple[int, int]
    quantidade_de_amassados: tuple[int, int]
    sombra_superior: Faixa
    desfoque: Faixa
    ruido_do_sensor: Faixa
    qualidade_jpeg: tuple[int, int]
    chance_de_fundo_claro: float = 0.0
    forcar_formato_retrato: bool = False


PERFIL_PADRAO = Perfil(
    nome="padrao",
    fracao_da_largura_do_papel=(0.62, 0.88),
    angulo_maximo_em_graus=2.5,
    inclinacao_maxima=0.02,
    forca_da_tinta=(0.55, 0.95),
    irregularidade_da_tinta=(0.10, 0.50),
    falhas_da_tinta=(0.0, 0.03),
    quantidade_de_dobras=(1, 3),
    quantidade_de_amassados=(0, 3),
    sombra_superior=(0.15, 0.65),
    desfoque=(0.4, 1.3),
    ruido_do_sensor=(2.0, 6.0),
    qualidade_jpeg=(55, 90),
)

PERFIL_LEVE = Perfil(
    nome="leve",
    fracao_da_largura_do_papel=(0.70, 0.90),
    angulo_maximo_em_graus=1.5,
    inclinacao_maxima=0.01,
    forca_da_tinta=(0.75, 0.97),
    irregularidade_da_tinta=(0.05, 0.25),
    falhas_da_tinta=(0.0, 0.01),
    quantidade_de_dobras=(0, 2),
    quantidade_de_amassados=(0, 1),
    sombra_superior=(0.05, 0.35),
    desfoque=(0.3, 0.9),
    ruido_do_sensor=(1.0, 3.5),
    qualidade_jpeg=(72, 92),
    forcar_formato_retrato=True,
)

PERFIL_MEDIO = Perfil(
    nome="medio",
    fracao_da_largura_do_papel=(0.60, 0.88),
    angulo_maximo_em_graus=3.5,
    inclinacao_maxima=0.025,
    forca_da_tinta=(0.5, 0.9),
    irregularidade_da_tinta=(0.15, 0.55),
    falhas_da_tinta=(0.0, 0.04),
    quantidade_de_dobras=(1, 3),
    quantidade_de_amassados=(1, 4),
    sombra_superior=(0.15, 0.65),
    desfoque=(0.7, 1.5),
    ruido_do_sensor=(3.0, 7.0),
    qualidade_jpeg=(55, 85),
    chance_de_fundo_claro=0.15,
    forcar_formato_retrato=True,
)

PERFIL_FORTE = Perfil(
    nome="forte",
    fracao_da_largura_do_papel=(0.55, 0.85),
    angulo_maximo_em_graus=6.0,
    inclinacao_maxima=0.04,
    forca_da_tinta=(0.38, 0.7),
    irregularidade_da_tinta=(0.3, 0.7),
    falhas_da_tinta=(0.02, 0.06),
    quantidade_de_dobras=(2, 4),
    quantidade_de_amassados=(2, 5),
    sombra_superior=(0.3, 0.8),
    desfoque=(1.1, 1.9),
    ruido_do_sensor=(5.0, 9.0),
    qualidade_jpeg=(40, 70),
    chance_de_fundo_claro=0.3,
    forcar_formato_retrato=True,
)

PERFIS_SORTEAVEIS = (PERFIL_LEVE, PERFIL_MEDIO, PERFIL_FORTE)
PESOS_DOS_PERFIS = (30, 45, 25)


def sortear_perfil(semente: int) -> Perfil:
    rng = random.Random(f"perfil-{semente}")
    return rng.choices(PERFIS_SORTEAVEIS, weights=PESOS_DOS_PERFIS)[0]
