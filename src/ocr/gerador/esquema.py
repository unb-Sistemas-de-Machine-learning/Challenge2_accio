import re
from datetime import date
from enum import StrEnum

from pydantic import BaseModel, Field, field_validator

TAMANHO_CHAVE_ACESSO = 44


class Unidade(StrEnum):
    UN = "UN"
    KG = "KG"
    G = "G"
    L = "L"
    ML = "ML"
    PCT = "PCT"
    CX = "CX"


class ItemNota(BaseModel):
    descricao: str = Field(min_length=1)
    quantidade: float = Field(gt=0)
    unidade: Unidade


class Nota(BaseModel):
    data: date
    itens: list[ItemNota] = Field(min_length=1)
    chave_acesso: str | None = None

    @field_validator("chave_acesso", mode="before")
    @classmethod
    def normalizar_chave_acesso(cls, valor: str | int | None) -> str | None:
        if valor is None:
            return None
        if isinstance(valor, int) and not isinstance(valor, bool):
            valor = str(valor)
        digitos = re.sub(r"\s", "", valor) if isinstance(valor, str) else ""
        if not (digitos.isdigit() and len(digitos) == TAMANHO_CHAVE_ACESSO):
            raise ValueError(f"chave_acesso deve ter {TAMANHO_CHAVE_ACESSO} dígitos")
        return digitos
