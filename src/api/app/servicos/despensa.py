from datetime import date, timedelta
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

from app.erros import ErroDeApi
from app.modelos import (
    AtualizacaoDeItemDespensa,
    ItemDespensa,
    NovoItemDespensa,
)

COLUNAS = "id, nome, nome_tbca, quantidade, unidade, origem, criado_em, atualizado_em"


def _item(linha: dict) -> ItemDespensa:
    return ItemDespensa.model_validate(linha)


def _nao_encontrado(item_id: int) -> ErroDeApi:
    return ErroDeApi(
        404, "item_nao_encontrado", f"Não existe item na despensa com o id {item_id}."
    )


def listar(conexao: psycopg.Connection, usuario_id: UUID) -> list[ItemDespensa]:
    with conexao.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            f"""
            SELECT {COLUNAS} FROM itens_despensa
            WHERE usuario_id = %s ORDER BY nome, id
            """,
            (usuario_id,),
        )
        return [_item(linha) for linha in cursor.fetchall()]


def listar_vencimentos(
    conexao: psycopg.Connection, usuario_id: UUID, dias: int
) -> list[ItemDespensa]:
    with conexao.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            f"""
            SELECT {COLUNAS} FROM itens_despensa
            WHERE usuario_id = %s AND validade IS NOT NULL
              AND validade <= %s
            ORDER BY validade, id
            """,
            (usuario_id, date.today() + timedelta(days=dias)),
        )
        return [_item(linha) for linha in cursor.fetchall()]


def adicionar(
    conexao: psycopg.Connection,
    item: NovoItemDespensa,
    usuario_id: UUID,
    origem: str = "manual",
    item_nota_id: int | None = None,
) -> ItemDespensa:
    with conexao.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            f"""
            INSERT INTO itens_despensa
                (nome, nome_tbca, quantidade, unidade, origem, item_nota_id, usuario_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING {COLUNAS}
            """,
            (
                item.nome.strip(),
                item.nome_tbca.strip()
                if item.nome_tbca and item.nome_tbca.strip()
                else None,
                item.quantidade,
                item.unidade,
                origem,
                item_nota_id,
                usuario_id,
            ),
        )
        return _item(cursor.fetchone())


def atualizar(
    conexao: psycopg.Connection,
    item_id: int,
    usuario_id: UUID,
    mudancas: AtualizacaoDeItemDespensa,
) -> ItemDespensa:
    campos = mudancas.model_dump(exclude_unset=True)
    obrigatorios_nulos = [
        c
        for c in ("nome", "quantidade", "unidade")
        if c in campos and campos[c] is None
    ]
    if obrigatorios_nulos:
        raise ErroDeApi(
            422,
            "dados_invalidos",
            f"Não pode ser nulo: {', '.join(obrigatorios_nulos)}.",
        )
    if not campos:
        return obter(conexao, item_id, usuario_id)
    atribuicoes = ", ".join(f"{campo} = %s" for campo in campos)
    with conexao.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            f"""
            UPDATE itens_despensa SET {atribuicoes}, atualizado_em = now()
            WHERE id = %s AND usuario_id = %s RETURNING {COLUNAS}
            """,
            (*campos.values(), item_id, usuario_id),
        )
        linha = cursor.fetchone()
    if linha is None:
        raise _nao_encontrado(item_id)
    return _item(linha)


def obter(conexao: psycopg.Connection, item_id: int, usuario_id: UUID) -> ItemDespensa:
    with conexao.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            f"""
            SELECT {COLUNAS} FROM itens_despensa
            WHERE id = %s AND usuario_id = %s
            """,
            (item_id, usuario_id),
        )
        linha = cursor.fetchone()
    if linha is None:
        raise _nao_encontrado(item_id)
    return _item(linha)


def remover(conexao: psycopg.Connection, item_id: int, usuario_id: UUID) -> None:
    removidos = conexao.execute(
        "DELETE FROM itens_despensa WHERE id = %s AND usuario_id = %s",
        (item_id, usuario_id),
    ).rowcount
    if removidos == 0:
        raise _nao_encontrado(item_id)
