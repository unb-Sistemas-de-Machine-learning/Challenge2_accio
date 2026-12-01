import os
from typing import TypeVar

from pydantic import BaseModel

from app.erros import ErroDeApi

VARIAVEL_DO_MODO_MOCK = "MOCK"
NAO_IMPLEMENTADO = 501

T = TypeVar("T", bound=BaseModel)


def modo_mock() -> bool:
    return os.getenv(VARIAVEL_DO_MODO_MOCK) == "1"


def exemplo(modelo: type[T], posicao: int = 0) -> T:
    exemplos = modelo.model_config["json_schema_extra"]["examples"]
    return modelo.model_validate(exemplos[posicao])


def exigir_mock(servico: str) -> None:
    if not modo_mock():
        raise ErroDeApi(
            NAO_IMPLEMENTADO,
            "nao_implementado",
            f"{servico} ainda não foi implementado; use MOCK=1 para respostas de exemplo.",
        )
