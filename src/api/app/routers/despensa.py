from fastapi import APIRouter, Query

from app.erros import RESPOSTAS_DE_ERRO
from app.mock import exemplo, exigir_mock
from app.modelos import (
    AtualizacaoDeItemDespensa,
    ItemDespensa,
    NovoItemDespensa,
)

router = APIRouter(prefix="/despensa", tags=["despensa"])


@router.get("", response_model=list[ItemDespensa], responses=RESPOSTAS_DE_ERRO)
def listar_despensa() -> list[ItemDespensa]:
    exigir_mock("A listagem da despensa")
    return [exemplo(ItemDespensa)]


@router.get(
    "/vencimentos", response_model=list[ItemDespensa], responses=RESPOSTAS_DE_ERRO
)
def listar_vencimentos(
    dias: int = Query(3, ge=0, le=60, description="Janela, a partir de hoje"),
) -> list[ItemDespensa]:
    exigir_mock("A lista de vencimentos")
    return [exemplo(ItemDespensa)]


@router.post(
    "/itens", response_model=ItemDespensa, status_code=201, responses=RESPOSTAS_DE_ERRO
)
def adicionar_item(item: NovoItemDespensa) -> ItemDespensa:
    exigir_mock("A inclusão de item na despensa")
    return exemplo(ItemDespensa).model_copy(
        update={**item.model_dump(), "origem": "manual"}
    )


@router.patch(
    "/itens/{item_id}", response_model=ItemDespensa, responses=RESPOSTAS_DE_ERRO
)
def atualizar_item(item_id: int, mudancas: AtualizacaoDeItemDespensa) -> ItemDespensa:
    exigir_mock("A edição de item da despensa")
    return exemplo(ItemDespensa).model_copy(
        update={"id": item_id, **mudancas.model_dump(exclude_unset=True)}
    )


@router.delete("/itens/{item_id}", status_code=204, responses=RESPOSTAS_DE_ERRO)
def remover_item(item_id: int) -> None:
    exigir_mock("A remoção de item da despensa")
