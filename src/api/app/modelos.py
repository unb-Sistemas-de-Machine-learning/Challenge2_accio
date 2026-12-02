from datetime import date, datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Quantidade = Annotated[float, Field(gt=0, description="Maior que zero")]
ChaveDeAcesso = Annotated[
    str, Field(pattern=r"^[0-9]{44}$", description="44 dígitos, sem espaços")
]


class Unidade(StrEnum):
    UN = "UN"
    KG = "KG"
    G = "G"
    L = "L"
    ML = "ML"
    PCT = "PCT"
    CX = "CX"


class Perfil(StrEnum):
    PRATICO = "pratico"
    NUTRICAO = "nutricao"


class StatusDaNota(StrEnum):
    RASCUNHO = "rascunho"
    CONFIRMADA = "confirmada"
    DESCARTADA = "descartada"


def _exemplos(*exemplos: dict) -> ConfigDict:
    return ConfigDict(json_schema_extra={"examples": list(exemplos)})


class Erro(BaseModel):
    model_config = _exemplos(
        {"codigo": "nota_nao_encontrada", "detalhe": "Não existe nota com o id 42."}
    )

    codigo: str
    detalhe: str


class Saude(BaseModel):
    model_config = _exemplos({"status": "ok", "banco": "ok"})

    status: Literal["ok", "erro"]
    banco: Literal["ok", "indisponivel"]


class ItemDespensa(BaseModel):
    model_config = _exemplos(
        {
            "id": 7,
            "nome": "leite integral",
            "nome_tbca": "Leite, de vaca, integral",
            "quantidade": 2,
            "unidade": "UN",
            "validade": "2026-12-10",
            "origem": "nota",
            "criado_em": "2026-11-20T18:30:00Z",
            "atualizado_em": "2026-11-20T18:30:00Z",
        }
    )

    id: int
    nome: str
    nome_tbca: str | None = Field(
        None, description="Chave para cruzar com as receitas; pode faltar"
    )
    quantidade: Quantidade
    unidade: Unidade
    validade: date | None = None
    origem: Literal["nota", "manual", "chat"]
    criado_em: datetime
    atualizado_em: datetime


NomeDeItem = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class NovoItemDespensa(BaseModel):
    model_config = _exemplos(
        {"nome": "arroz", "quantidade": 1, "unidade": "KG", "validade": "2027-03-01"}
    )

    nome: NomeDeItem
    quantidade: Quantidade
    unidade: Unidade
    validade: date | None = None


class AtualizacaoDeItemDespensa(BaseModel):
    model_config = _exemplos({"quantidade": 1.5, "validade": "2026-12-15"})

    nome: NomeDeItem | None = None
    quantidade: Quantidade | None = None
    unidade: Unidade | None = None
    validade: date | None = None


class ItemLido(BaseModel):
    model_config = _exemplos(
        {
            "id": 31,
            "ordem": 1,
            "descricao": "LEITE INT PARM 1L",
            "quantidade": 2,
            "unidade": "UN",
            "alimento": True,
            "origem": "ocr",
        }
    )

    id: int
    ordem: int = Field(ge=1)
    descricao: str = Field(description="Como impressa na nota")
    quantidade: Quantidade
    unidade: Unidade
    alimento: bool | None = Field(
        None, description="Decidido pelo porteiro; vazio se ainda não avaliado"
    )
    origem: Literal["ocr", "usuario"]


class RascunhoDeNota(BaseModel):
    model_config = _exemplos(
        {
            "nota_id": 12,
            "status": "rascunho",
            "data": "2026-11-20",
            "chave_acesso": "35261112345678000190650010000123410001234512",
            "repetida": False,
            "nota_repetida_id": None,
            "itens": [ItemLido.model_config["json_schema_extra"]["examples"][0]],
        }
    )

    nota_id: int
    status: StatusDaNota
    data: date | None = None
    chave_acesso: ChaveDeAcesso | None = None
    repetida: bool = Field(
        description="Verdadeiro se a nota já foi enviada; nesse caso nenhum rascunho novo é criado"
    )
    nota_repetida_id: int | None = Field(
        None, description="Id da nota existente quando `repetida` é verdadeira"
    )
    itens: list[ItemLido]


class ItemConfirmado(BaseModel):
    model_config = _exemplos(
        {
            "item_id": 31,
            "descricao": "LEITE INTEGRAL 1L",
            "quantidade": 2,
            "unidade": "UN",
            "validade": "2026-12-10",
        }
    )

    item_id: int | None = Field(
        None, description="Vazio para item que o OCR não leu e o usuário adicionou"
    )
    descricao: str = Field(min_length=1)
    quantidade: Quantidade
    unidade: Unidade
    validade: date | None = None


class ConfirmacaoDeNota(BaseModel):
    model_config = _exemplos(
        {
            "data": "2026-11-20",
            "chave_acesso": None,
            "itens": [ItemConfirmado.model_config["json_schema_extra"]["examples"][0]],
        }
    )

    data: date | None = Field(None, description="Informe só se o usuário corrigiu")
    chave_acesso: ChaveDeAcesso | None = None
    itens: list[ItemConfirmado] = Field(
        description="Lista final. Itens do OCR que ficarem de fora contam como removidos"
    )


class NotaConfirmada(BaseModel):
    model_config = _exemplos(
        {
            "nota_id": 12,
            "status": "confirmada",
            "itens_na_despensa": [
                ItemDespensa.model_config["json_schema_extra"]["examples"][0]
            ],
            "correcoes_registradas": 1,
        }
    )

    nota_id: int
    status: StatusDaNota
    itens_na_despensa: list[ItemDespensa]
    correcoes_registradas: int = Field(ge=0)


class NotaDescartada(BaseModel):
    model_config = _exemplos({"nota_id": 12, "status": "descartada"})

    nota_id: int
    status: StatusDaNota


class ItemOcr(BaseModel):
    descricao: str
    quantidade: Quantidade
    unidade: Unidade


class NotaLida(BaseModel):
    model_config = _exemplos(
        {
            "data": "2026-11-20",
            "itens": [
                {"descricao": "LEITE INT PARM 1L", "quantidade": 2, "unidade": "UN"},
                {"descricao": "BANANA PRATA KG", "quantidade": 0.512, "unidade": "KG"},
            ],
            "chave_acesso": "35261112345678000190650010000123410001234512",
        }
    )

    data: date
    itens: list[ItemOcr] = Field(min_length=1)
    chave_acesso: ChaveDeAcesso | None = None


class PedidoDeChat(BaseModel):
    model_config = _exemplos(
        {
            "mensagem": "O que posso cozinhar hoje com o que tenho?",
            "perfil": "pratico",
            "conversa_id": None,
            "nota_id": None,
        }
    )

    mensagem: str = Field(min_length=1)
    perfil: Perfil
    conversa_id: str | None = Field(
        None, description="Vazio na primeira mensagem; a resposta devolve o id"
    )
    nota_id: int | None = Field(
        None, description="Rascunho já criado em POST /notas para o agente revisar"
    )


class ReceitaCitada(BaseModel):
    model_config = _exemplos(
        {
            "id": 1504,
            "titulo": "Chicken fried rice",
            "link": "https://exemplo.com/receita/1504",
            "ingredientes_que_faltam": ["soy sauce"],
            "kcal": 520,
            "nutricao_estimada": True,
        }
    )

    id: int
    titulo: str
    link: str | None = None
    ingredientes_que_faltam: list[str]
    kcal: float | None = Field(None, description="Só no perfil nutrição")
    nutricao_estimada: bool | None = Field(
        None, description="Verdadeiro quando os valores são estimativa do LLM"
    )


class RespostaDeChat(BaseModel):
    model_config = _exemplos(
        {
            "conversa_id": "c-7f3a",
            "resposta": "Com arroz e ovos dá para fazer um arroz frito rápido. Falta só o shoyu.",
            "receitas_citadas": [
                ReceitaCitada.model_config["json_schema_extra"]["examples"][0]
            ],
            "rascunho_nota_id": None,
        }
    )

    conversa_id: str
    resposta: str
    receitas_citadas: list[ReceitaCitada]
    rascunho_nota_id: int | None = None
