from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, Query

from app.database import obter_conexao
from app.erros import RESPOSTAS_DE_ERRO
from app.mock import exemplo, modo_mock
from app.modelos import (
    AtualizacaoDeItemDespensa,
    ItemDespensa,
    NovoItemDespensa,
)
from app.servicos import despensa

router = APIRouter(prefix="/despensa", tags=["despensa"])

Conexao = Annotated[psycopg.Connection | None, Depends(obter_conexao)]


@router.get("", response_model=list[ItemDespensa], responses=RESPOSTAS_DE_ERRO)
def listar_despensa(conexao: Conexao) -> list[ItemDespensa]:
    if modo_mock():
        return [exemplo(ItemDespensa)]
    return despensa.listar(conexao)


@router.get(
    "/vencimentos", response_model=list[ItemDespensa], responses=RESPOSTAS_DE_ERRO
)
def listar_vencimentos(
    conexao: Conexao,
    dias: int = Query(3, ge=0, le=60, description="Janela, a partir de hoje"),
) -> list[ItemDespensa]:
    if modo_mock():
        return [exemplo(ItemDespensa)]
    return despensa.listar_vencimentos(conexao, dias)


@router.post(
    "/itens", response_model=ItemDespensa, status_code=201, responses=RESPOSTAS_DE_ERRO
)
def adicionar_item(item: NovoItemDespensa, conexao: Conexao) -> ItemDespensa:
    if modo_mock():
        return exemplo(ItemDespensa).model_copy(
            update={**item.model_dump(), "origem": "manual"}
        )
    return despensa.adicionar(conexao, item)


@router.patch(
    "/itens/{item_id}", response_model=ItemDespensa, responses=RESPOSTAS_DE_ERRO
)
def atualizar_item(
    item_id: int, mudancas: AtualizacaoDeItemDespensa, conexao: Conexao
) -> ItemDespensa:
    if modo_mock():
        return exemplo(ItemDespensa).model_copy(
            update={"id": item_id, **mudancas.model_dump(exclude_unset=True)}
        )
    return despensa.atualizar(conexao, item_id, mudancas)


@router.delete("/itens/{item_id}", status_code=204, responses=RESPOSTAS_DE_ERRO)
def remover_item(item_id: int, conexao: Conexao) -> None:
    if not modo_mock():
        despensa.remover(conexao, item_id)
