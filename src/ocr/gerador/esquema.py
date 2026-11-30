import re
from datetime import date
from enum import StrEnum

from pydantic import BaseModel, Field, field_validator, model_validator

TAMANHO_CHAVE_ACESSO = 44
PADRAO_CNPJ = re.compile(r"^\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}$")
TOLERANCIA_ARREDONDAMENTO_ITEM = 0.01
TOLERANCIA_ARREDONDAMENTO_TOTAL = 0.005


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
    preco_unitario: float = Field(gt=0)
    preco_total: float = Field(gt=0)

    @model_validator(mode="after")
    def validar_preco_total(self) -> "ItemNota":
        esperado = self.quantidade * self.preco_unitario
        if abs(self.preco_total - esperado) > TOLERANCIA_ARREDONDAMENTO_ITEM:
            raise ValueError(
                f"preco_total {self.preco_total} difere de quantidade x preco_unitario "
                f"({esperado:.2f}) em '{self.descricao}'"
            )
        return self


class Nota(BaseModel):
    mercado: str = Field(min_length=1)
    cnpj: str | None = None
    data: date
    itens: list[ItemNota] = Field(min_length=1)
    total: float = Field(gt=0)
    chave_acesso: str | None = None

    @field_validator("cnpj")
    @classmethod
    def validar_cnpj(cls, valor: str | None) -> str | None:
        if valor is not None and not PADRAO_CNPJ.match(valor):
            raise ValueError("cnpj deve estar no formato 00.000.000/0000-00")
        return valor

    @field_validator("chave_acesso", mode="before")
    @classmethod
    def normalizar_chave_acesso(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        digitos = re.sub(r"\s", "", valor)
        if not (digitos.isdigit() and len(digitos) == TAMANHO_CHAVE_ACESSO):
            raise ValueError(f"chave_acesso deve ter {TAMANHO_CHAVE_ACESSO} dígitos")
        return digitos

    @model_validator(mode="after")
    def validar_total(self) -> "Nota":
        soma = sum(item.preco_total for item in self.itens)
        if abs(soma - self.total) > TOLERANCIA_ARREDONDAMENTO_TOTAL:
            raise ValueError(
                f"total {self.total} difere da soma dos itens ({soma:.2f})"
            )
        return self
