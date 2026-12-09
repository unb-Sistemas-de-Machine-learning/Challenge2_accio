from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
)


def _validar_precisao_quantidade(valor: object) -> object:
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError):
        return valor

    if not numero.is_finite() or numero <= 0:
        return valor

    tupla = numero.as_tuple()
    digitos = list(tupla.digits)
    expoente = tupla.exponent
    while digitos and digitos[-1] == 0:
        digitos.pop()
        expoente += 1

    digitos_inteiros = max(len(digitos) + expoente, 0)
    casas_decimais = max(-expoente, 0)
    if digitos_inteiros > 7 or casas_decimais > 3:
        raise ValueError("A quantidade excede a precisão permitida.")
    return valor


Quantidade = Annotated[
    float,
    BeforeValidator(_validar_precisao_quantidade),
    Field(
        gt=0,
        le=9_999_999.999,
        description="Até 7 dígitos inteiros e 3 casas decimais",
    ),
]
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


class CredenciaisDeConta(BaseModel):
    email: EmailStr
    senha: str = Field(min_length=8, max_length=128)


class ContaPublica(BaseModel):
    id: UUID
    email: EmailStr


class SessaoDeConta(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    usuario: ContaPublica


class PerfilDoUsuario(BaseModel):
    perfil: Perfil = Perfil.PRATICO
    aversoes_alergias: list[str] = Field(default_factory=list)
    preferencias: list[str] = Field(default_factory=list)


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
    origem: Literal["nota", "manual", "chat"]
    criado_em: datetime
    atualizado_em: datetime


NomeDeItem = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class NovoItemDespensa(BaseModel):
    model_config = _exemplos({"nome": "arroz", "quantidade": 1, "unidade": "KG"})
    nome: NomeDeItem
    nome_tbca: str | None = Field(None, min_length=1)
    quantidade: Quantidade
    unidade: Unidade


class AtualizacaoDeItemDespensa(BaseModel):
    model_config = _exemplos(
        {
            "quantidade": 1.5,
            "nome_tbca": "Leite, de vaca, integral",
        }
    )
    nome: NomeDeItem | None = None
    nome_tbca: str | None = Field(None, min_length=1)
    quantidade: Quantidade | None = None
    unidade: Unidade | None = None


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
        },
        {
            "id": 32,
            "ordem": 2,
            "descricao": "ARROZ 5Kg",
            "quantidade": 1,
            "unidade": "UN",
            "alimento": True,
            "origem": "ocr",
        },
        {
            "id": 33,
            "ordem": 3,
            "descricao": "Peito de frango congelado",
            "quantidade": 1,
            "unidade": "KG",
            "alimento": True,
            "origem": "ocr",
        },
    )

    id: int
    ordem: int = Field(ge=1)
    descricao: str | None = Field(
        None, min_length=1, description="Como impressa na nota; nula se não lida"
    )
    quantidade: Quantidade | None = None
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
            "itens": [
                ItemLido.model_config["json_schema_extra"]["examples"][0],
                ItemLido.model_config["json_schema_extra"]["examples"][1],
                ItemLido.model_config["json_schema_extra"]["examples"][2],
            ],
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
        }
    )

    item_id: int | None = Field(
        None, description="Vazio para item que o OCR não leu e o usuário adicionou"
    )
    descricao: str = Field(min_length=1)
    quantidade: Quantidade
    unidade: Unidade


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
    descricao: str | None = Field(None, min_length=1)
    quantidade: Quantidade | None = None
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
            "texto_exibido": None,
            "perfil": "pratico",
            "conversa_id": None,
            "nota_id": None,
            "salvar_historico": True,
        }
    )

    mensagem: str = Field(min_length=1)
    texto_exibido: str | None = Field(
        None,
        min_length=1,
        description="Texto da mensagem como aparece no app; não inclui contexto do perfil",
    )
    perfil: Perfil
    conversa_id: str | None = Field(
        None, description="Id devolvido pelo histórico ou por um turno anterior"
    )
    salvar_historico: bool = Field(
        True,
        description="False para consultas pontuais de telas que não são o Chat",
    )
    nota_id: int | None = Field(
        None, description="Rascunho já criado em POST /notas para o agente revisar"
    )
    imagem_base64: str | None = Field(
        None,
        max_length=14_000_000,
        description="Foto da nota (JPEG, PNG ou WebP) para o Inventário ler; "
        "a resposta traz `rascunho_nota_id`",
    )


class ValoresNutricionaisReceita(BaseModel):
    calorias_kcal: float | None = Field(
        None, description="Estimativa por porção, em quilocalorias"
    )
    proteinas_g: float | None = Field(None, description="Estimativa por porção")
    carboidratos_g: float | None = Field(None, description="Estimativa por porção")
    gorduras_totais_g: float | None = Field(None, description="Estimativa por porção")
    gorduras_saturadas_g: float | None = Field(
        None, description="Estimativa por porção"
    )
    fibras_g: float | None = Field(None, description="Estimativa por porção")
    acucares_g: float | None = Field(None, description="Estimativa por porção")
    sodio_mg: float | None = Field(None, description="Estimativa por porção")
    estimada: bool = Field(
        description="Verdadeiro quando os valores não vêm de análise laboratorial"
    )


class IngredienteReceita(BaseModel):
    nome: str
    quantidade: str = Field(
        description="Quantidade e unidade culinária, por exemplo '200 g' ou 'a gosto'"
    )


class ReceitaCitada(BaseModel):
    model_config = _exemplos(
        {
            "id": 1504,
            "titulo": "Arroz frito com ovo",
            "descricao": "Uma refeição rápida com arroz e ovos, finalizada com shoyu.",
            "link": "https://exemplo.com/receita/1504",
            "ingredientes_que_tenho": [
                {"nome": "arroz cozido", "quantidade": "2 xícaras (300 g)"},
                {"nome": "ovos", "quantidade": "2 unidades"},
            ],
            "ingredientes_que_faltam": [
                {"nome": "shoyu", "quantidade": "1 colher de sopa"}
            ],
            "porcoes": 2,
            "tempo_preparo_min": 20,
            "modo_preparo": [
                "Aqueça 1 colher de chá de óleo em uma frigideira.",
                "Quebre 2 ovos e mexa até ficarem cozidos.",
                "Acrescente 2 xícaras (300 g) de arroz cozido e misture por 3 minutos.",
                "Junte 1 colher de sopa de shoyu, misture e sirva.",
            ],
            "valores_nutricionais": {
                "calorias_kcal": 420,
                "proteinas_g": 14,
                "carboidratos_g": 62,
                "gorduras_totais_g": 12,
                "gorduras_saturadas_g": 3.2,
                "fibras_g": 2.4,
                "acucares_g": 2.1,
                "sodio_mg": 680,
                "estimada": True,
            },
        }
    )

    id: int
    titulo: str
    descricao: str
    link: str | None = None
    ingredientes_que_tenho: list[IngredienteReceita]
    ingredientes_que_faltam: list[IngredienteReceita]
    porcoes: int = Field(gt=0)
    tempo_preparo_min: int = Field(gt=0)
    modo_preparo: list[str] = Field(min_length=1)
    valores_nutricionais: ValoresNutricionaisReceita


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


class MensagemDeChat(BaseModel):
    id: int
    autor: Literal["voce", "assistente"]
    texto: str
    receitas_citadas: list[ReceitaCitada] = Field(default_factory=list)
    mostrar_nutricao: bool = False


class HistoricoDoChat(BaseModel):
    model_config = _exemplos(
        {
            "conversa_id": "c-7f3a",
            "mensagens": [
                {
                    "id": 1,
                    "autor": "voce",
                    "texto": "O que posso cozinhar hoje?",
                    "receitas_citadas": [],
                    "mostrar_nutricao": False,
                },
                {
                    "id": 2,
                    "autor": "assistente",
                    "texto": "Você pode fazer arroz frito com ovo.",
                    "receitas_citadas": [],
                    "mostrar_nutricao": False,
                },
            ],
        }
    )

    conversa_id: str
    mensagens: list[MensagemDeChat]


class NovaUtilizacaoDeReceita(BaseModel):
    model_config = _exemplos(
        {
            "receita": ReceitaCitada.model_config["json_schema_extra"]["examples"][0],
            "mostrar_nutricao": False,
        }
    )

    receita: ReceitaCitada
    mostrar_nutricao: bool = False


class IngredienteDescontado(BaseModel):
    item_despensa_id: int
    nome: str
    quantidade_descontada: float
    quantidade_restante: float
    unidade: Unidade


class IngredienteIgnorado(BaseModel):
    nome: str
    motivo: str


class ResultadoDeDesconto(BaseModel):
    model_config = _exemplos({"descontados": [], "ignorados": []})

    descontados: list[IngredienteDescontado]
    ignorados: list[IngredienteIgnorado]


class UtilizacaoDeReceita(BaseModel):
    id: int
    usada_em: datetime
    receita: ReceitaCitada
    mostrar_nutricao: bool = False
    desconto: ResultadoDeDesconto | None = None
