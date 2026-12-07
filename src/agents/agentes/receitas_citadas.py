"""Monta as receitas citadas no formato `ReceitaCitada` do contrato do /chat.

Os números (nutrição por porção, porções, tempo) e o link vêm do acervo; o LLM só
traduz, separa o que o usuário tem do que falta e escreve o modo de preparo."""

import json
import logging
from decimal import Decimal
from uuid import UUID

from app.servicos import despensa
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

from agentes.banco import AbrirConexao
from agentes.prompts import carregar_prompt

NOME = "receitas_citadas"
PREPARO_NO_LINK = "Siga o modo de preparo da receita original, no link."
DADOS_DAS_RECEITAS = """
    SELECT id, titulo, link, ingredientes_texto, instrucoes, porcoes, tempo_min,
           kcal, proteina_g, carboidrato_g, gordura_g, acucar_g
    FROM receitas WHERE id = ANY(%s)
"""

logger = logging.getLogger(__name__)


class IngredienteTraduzido(BaseModel):
    nome: str
    quantidade: str
    tenho: bool


class ReceitaTraduzida(BaseModel):
    id: int
    titulo: str
    descricao: str
    ingredientes: list[IngredienteTraduzido]
    modo_preparo: list[str]
    porcoes_estimadas: int = Field(gt=0)
    tempo_estimado_min: int = Field(gt=0)


class Traducao(BaseModel):
    """As receitas citadas, em português do Brasil."""

    receitas: list[ReceitaTraduzida]


def _por_porcao(valor: Decimal | None) -> float | None:
    return None if valor is None else round(float(valor), 1)


def _ingredientes(traduzida: ReceitaTraduzida, tenho: bool) -> list[dict]:
    return [
        {"nome": i.nome, "quantidade": i.quantidade}
        for i in traduzida.ingredientes
        if i.tenho is tenho
    ]


def receita_citada(linha: dict, traduzida: ReceitaTraduzida) -> dict:
    return {
        "id": linha["id"],
        "titulo": traduzida.titulo,
        "descricao": traduzida.descricao,
        "link": linha["link"],
        "ingredientes_que_tenho": _ingredientes(traduzida, tenho=True),
        "ingredientes_que_faltam": _ingredientes(traduzida, tenho=False),
        "porcoes": linha["porcoes"] or traduzida.porcoes_estimadas,
        "tempo_preparo_min": linha["tempo_min"] or traduzida.tempo_estimado_min,
        "modo_preparo": traduzida.modo_preparo or [PREPARO_NO_LINK],
        "valores_nutricionais": {
            "calorias_kcal": _por_porcao(linha["kcal"]),
            "proteinas_g": _por_porcao(linha["proteina_g"]),
            "carboidratos_g": _por_porcao(linha["carboidrato_g"]),
            "gorduras_totais_g": _por_porcao(linha["gordura_g"]),
            "gorduras_saturadas_g": None,
            "fibras_g": None,
            "acucares_g": _por_porcao(linha["acucar_g"]),
            "sodio_mg": None,
            "estimada": True,
        },
    }


def criar_montador_de_receitas(modelo: BaseChatModel, abrir_conexao: AbrirConexao):
    prompt, versao = carregar_prompt(NOME)
    tradutor = modelo.with_structured_output(Traducao, method="function_calling")

    def montar(
        receitas_citadas: list[int],
        cruzamentos: list[dict],
        usuario_id: UUID,
        config: dict | None = None,
    ) -> list[dict]:
        if not receitas_citadas:
            return []
        with abrir_conexao() as conexao:
            with conexao.cursor(row_factory=dict_row) as cursor:
                cursor.execute(DADOS_DAS_RECEITAS, (receitas_citadas,))
                linhas = {linha["id"]: linha for linha in cursor.fetchall()}
            itens = despensa.listar(conexao, usuario_id)
        cruzamento_de = {c["receita_id"]: c for c in cruzamentos}
        pedido = {
            "despensa": [item.nome for item in itens],
            "receitas": [
                {
                    "id": id_,
                    "titulo": linhas[id_]["titulo"],
                    "ingredientes": linhas[id_]["ingredientes_texto"],
                    "modo_de_preparo": linhas[id_]["instrucoes"],
                    "cruzamento": cruzamento_de.get(id_),
                }
                for id_ in receitas_citadas
                if id_ in linhas
            ],
        }
        try:
            traducao = tradutor.invoke(
                [
                    SystemMessage(prompt),
                    HumanMessage(json.dumps(pedido, ensure_ascii=False)),
                ],
                config,
            )
        except Exception:
            logger.exception("falha ao montar as receitas citadas %s", receitas_citadas)
            return []
        traduzidas = {r.id: r for r in traducao.receitas}
        return [
            receita_citada(linhas[id_], traduzidas[id_])
            for id_ in receitas_citadas
            if id_ in linhas and id_ in traduzidas
        ]

    montar.versao_do_prompt = versao
    return montar
