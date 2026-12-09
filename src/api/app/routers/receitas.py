from datetime import UTC, datetime
from itertools import count
from typing import Annotated
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends

from app.database import obter_conexao
from app.erros import RESPOSTAS_DE_ERRO, ErroDeApi
from app.mock import modo_mock
from app.modelos import (
    IngredienteIgnorado,
    NovaUtilizacaoDeReceita,
    ResultadoDeDesconto,
    UtilizacaoDeReceita,
)
from app.seguranca import UsuarioAtual
from app.servicos import receitas

router = APIRouter(prefix="/receitas", tags=["receitas"])

Conexao = Annotated[psycopg.Connection | None, Depends(obter_conexao)]
_mock_usos: dict[UUID, list[UtilizacaoDeReceita]] = {}
_mock_proximo_id = count(1)


def _usos_mock(usuario_id: UUID) -> list[UtilizacaoDeReceita]:
    return _mock_usos.setdefault(usuario_id, [])


def _desconto_mock(uso: UtilizacaoDeReceita, aplicar: bool) -> ResultadoDeDesconto:
    if uso.desconto is not None:
        return uso.desconto
    resultado = ResultadoDeDesconto(
        descontados=[],
        ignorados=[
            IngredienteIgnorado(nome=item.nome, motivo="modo_mock_sem_despensa")
            for item in uso.receita.ingredientes_que_tenho
        ],
    )
    if aplicar:
        uso.desconto = resultado
    return resultado


@router.get(
    "/usos",
    response_model=list[UtilizacaoDeReceita],
    responses=RESPOSTAS_DE_ERRO,
)
def listar_usos(
    conexao: Conexao, usuario_id: UsuarioAtual
) -> list[UtilizacaoDeReceita]:
    if modo_mock():
        return list(reversed(_usos_mock(usuario_id)))
    return receitas.listar(conexao, usuario_id)


@router.post(
    "/usos",
    response_model=UtilizacaoDeReceita,
    status_code=201,
    responses=RESPOSTAS_DE_ERRO,
)
def registrar_uso(
    pedido: NovaUtilizacaoDeReceita,
    conexao: Conexao,
    usuario_id: UsuarioAtual,
) -> UtilizacaoDeReceita:
    if modo_mock():
        uso = UtilizacaoDeReceita(
            id=next(_mock_proximo_id),
            usada_em=datetime.now(UTC),
            receita=pedido.receita,
            mostrar_nutricao=pedido.mostrar_nutricao,
        )
        usos = _usos_mock(usuario_id)
        usos.append(uso)
        del usos[:-7]
        return uso
    return receitas.registrar(
        conexao, usuario_id, pedido.receita, pedido.mostrar_nutricao
    )


@router.post(
    "/usos/{uso_id}/previsualizar-desconto",
    response_model=ResultadoDeDesconto,
    responses=RESPOSTAS_DE_ERRO,
)
def previsualizar_desconto(
    uso_id: int, conexao: Conexao, usuario_id: UsuarioAtual
) -> ResultadoDeDesconto:
    if modo_mock():
        uso = next((u for u in _usos_mock(usuario_id) if u.id == uso_id), None)
        if uso is None:
            raise ErroDeApi(404, "receita_nao_encontrada", "Receita não encontrada.")
        return _desconto_mock(uso, aplicar=False)
    return receitas.previsualizar_desconto(conexao, uso_id, usuario_id)


@router.post(
    "/usos/{uso_id}/descontar",
    response_model=ResultadoDeDesconto,
    responses=RESPOSTAS_DE_ERRO,
)
def descontar_ingredientes(
    uso_id: int, conexao: Conexao, usuario_id: UsuarioAtual
) -> ResultadoDeDesconto:
    if modo_mock():
        uso = next((u for u in _usos_mock(usuario_id) if u.id == uso_id), None)
        if uso is None:
            raise ErroDeApi(404, "receita_nao_encontrada", "Receita não encontrada.")
        return _desconto_mock(uso, aplicar=True)
    return receitas.descontar(conexao, uso_id, usuario_id)
