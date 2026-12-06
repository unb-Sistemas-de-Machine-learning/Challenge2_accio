import json
import os
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Literal

from PIL import Image, UnidentifiedImageError
from pydantic import ConfigDict, Field, ValidationError, model_validator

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
    anotado_por: str = Field(min_length=1)
    conferido_por: str | None = None
    dados_pessoais_borrados: bool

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


AVISO_SEM_BORRAR = "foto com dados pessoais visíveis: fica só nesta máquina"
AVISO_SEM_CONFERENCIA = "anotação sem conferência por uma segunda pessoa"


@dataclass(frozen=True)
class Resultado:
    amostras: list[Amostra]
    problemas: list[Problema]
    itens: int
    enquadramentos: list[str]
    avisos: list[Problema] = field(default_factory=list)

    def contar_avisos(self) -> dict[str, int]:
        return {
            "sem_borrar": sum(a.mensagem == AVISO_SEM_BORRAR for a in self.avisos),
            "sem_conferencia": sum(
                a.mensagem == AVISO_SEM_CONFERENCIA for a in self.avisos
            ),
        }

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
    mesma_pessoa = anotacao.conferido_por is not None and (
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
    avisos: list[Problema] = []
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
            avisos += [
                Problema(anotacoes[nome].name, texto) for texto in _avisos(anotacao)
            ]
    return Resultado(amostras, problemas, itens, enquadramentos, avisos)


def _avisos(anotacao: Anotacao) -> list[str]:
    avisos = []
    if not anotacao.dados_pessoais_borrados:
        avisos.append(AVISO_SEM_BORRAR)
    if anotacao.conferido_por is None:
        avisos.append(AVISO_SEM_CONFERENCIA)
    return avisos


def esqueleto(anotado_por: str) -> dict:
    return {
        "data": "AAAA-MM-DD",
        "enquadramento": "inteira",
        "itens": [{"descricao": "", "quantidade": 1, "unidade": "UN"}],
        "chave_acesso": None,
        "anotado_por": anotado_por,
        "conferido_por": None,
        "dados_pessoais_borrados": False,
    }


def criar_esqueletos(pasta: Path, anotado_por: str) -> list[Path]:
    criados = []
    for imagem in sorted(pasta.iterdir()):
        destino = imagem.with_suffix(".json")
        if imagem.suffix.lower() in EXTENSOES_DE_IMAGEM and not destino.exists():
            destino.write_text(
                json.dumps(esqueleto(anotado_por), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            criados.append(destino)
    return criados


def carregar_conjunto_real(pasta: Path) -> Resultado:
    resultado = validar_pasta(pasta)
    if not resultado.valido:
        raise ErroDeConfiguracao(
            f"o conjunto real tem {len(resultado.problemas)} problema(s); "
            "rode `python -m conjunto_real validar`"
        )
    return resultado
