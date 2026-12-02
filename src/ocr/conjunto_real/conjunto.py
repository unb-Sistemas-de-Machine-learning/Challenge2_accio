import json
import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Literal

from PIL import Image, UnidentifiedImageError
from pydantic import ConfigDict, ValidationError, model_validator

from gerador.esquema import Nota
from treino.dados import Amostra

VARIAVEL_DA_PASTA = "NOTAS_REAIS_DIR"
EXTENSOES_DE_IMAGEM = {".jpg", ".jpeg", ".png", ".webp"}
META_DE_NOTAS = 20
ETIQUETA_DO_GPS = 0x8825


class ErroDeConfiguracao(Exception):
    pass


class Anotacao(Nota):
    model_config = ConfigDict(extra="forbid")

    data: date | None = None
    enquadramento: Literal["inteira", "so_itens"] = "inteira"
    anotado_por: str
    conferido_por: str
    dados_pessoais_borrados: Literal[True]

    @model_validator(mode="after")
    def exigir_data_na_nota_inteira(self) -> "Anotacao":
        if self.enquadramento == "inteira" and self.data is None:
            raise ValueError("data é obrigatória quando a foto mostra a nota inteira")
        return self

    def rotulo(self) -> dict:
        rotulo = self.model_dump(mode="json", include={"data", "itens", "chave_acesso"})
        for campo in ("data", "chave_acesso"):
            if rotulo[campo] is None:
                del rotulo[campo]
        return rotulo


@dataclass(frozen=True)
class Problema:
    arquivo: str
    mensagem: str


@dataclass(frozen=True)
class Resultado:
    amostras: list[Amostra]
    problemas: list[Problema]
    itens: int
    enquadramentos: list[str]

    @property
    def valido(self) -> bool:
        return not self.problemas


def pasta_das_notas_reais(valor: str | None = None) -> Path:
    caminho = valor or os.environ.get(VARIAVEL_DA_PASTA)
    if not caminho:
        raise ErroDeConfiguracao(f"defina {VARIAVEL_DA_PASTA} ou passe --pasta")
    pasta = Path(caminho).expanduser().resolve()
    if not pasta.is_dir():
        raise ErroDeConfiguracao(f"a pasta não existe: {pasta}")
    if any((pai / ".git").exists() for pai in (pasta, *pasta.parents)):
        raise ErroDeConfiguracao(
            "a pasta está dentro de um repositório Git; notas reais ficam fora dele"
        )
    return pasta


def _descrever(erro: ValidationError) -> str:
    return "; ".join(
        f"{'.'.join(str(parte) for parte in e['loc']) or 'nota'}: {e['msg']}"
        for e in erro.errors()
    )


def _problemas_da_imagem(imagem: Path) -> list[str]:
    try:
        with Image.open(imagem) as foto:
            foto.verify()
        with Image.open(imagem) as foto:
            if foto.getexif().get_ifd(ETIQUETA_DO_GPS):
                return ["a foto traz localização (GPS) nos metadados; remova-a"]
    except (UnidentifiedImageError, OSError):
        return ["o arquivo não é uma imagem legível"]
    return []


def _ler_anotacao(arquivo: Path) -> tuple[Anotacao | None, list[str]]:
    try:
        bruto = json.loads(arquivo.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as erro:
        return None, [f"JSON ilegível: {erro}"]
    try:
        anotacao = Anotacao.model_validate(bruto)
    except ValidationError as erro:
        return None, [_descrever(erro)]
    problemas = []
    mesma_pessoa = (
        anotacao.anotado_por.strip().casefold()
        == anotacao.conferido_por.strip().casefold()
    )
    if mesma_pessoa:
        problemas.append(
            "conferido_por deve ser outra pessoa, diferente de anotado_por"
        )
    return anotacao, problemas


def validar_pasta(pasta: Path) -> Resultado:
    imagens = {
        arquivo.stem: arquivo
        for arquivo in sorted(pasta.iterdir())
        if arquivo.suffix.lower() in EXTENSOES_DE_IMAGEM
    }
    anotacoes = {arquivo.stem: arquivo for arquivo in sorted(pasta.glob("*.json"))}
    problemas: list[Problema] = []
    amostras: list[Amostra] = []
    enquadramentos: list[str] = []
    chaves: dict[str, str] = {}
    itens = 0

    for nome in sorted(anotacoes.keys() - imagens.keys()):
        problemas.append(Problema(anotacoes[nome].name, "não há foto com este nome"))
    for nome in sorted(imagens.keys() - anotacoes.keys()):
        problemas.append(Problema(imagens[nome].name, "falta o JSON com o mesmo nome"))

    for nome in sorted(imagens.keys() & anotacoes.keys()):
        achados = _problemas_da_imagem(imagens[nome])
        anotacao, do_json = _ler_anotacao(anotacoes[nome])
        achados += do_json
        if anotacao and anotacao.chave_acesso:
            anterior = chaves.setdefault(anotacao.chave_acesso, nome)
            if anterior != nome:
                achados.append(f"mesma chave de acesso de {anterior}")
        problemas += [Problema(anotacoes[nome].name, texto) for texto in achados]
        if anotacao and not achados:
            amostras.append(Amostra(imagens[nome], anotacao.rotulo()))
            enquadramentos.append(anotacao.enquadramento)
            itens += len(anotacao.itens)
    return Resultado(amostras, problemas, itens, enquadramentos)


def carregar_conjunto_real(pasta: Path) -> Resultado:
    resultado = validar_pasta(pasta)
    if not resultado.valido:
        raise ErroDeConfiguracao(
            f"o conjunto real tem {len(resultado.problemas)} problema(s); "
            "rode `python -m conjunto_real validar`"
        )
    return resultado
