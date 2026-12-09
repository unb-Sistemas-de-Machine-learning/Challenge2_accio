from uuid import UUID, uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.erros import ErroDeApi
from app.modelos import HistoricoDoChat, MensagemDeChat, RespostaDeChat

LIMITE_MENSAGENS_HISTORICO = 20


def _obter_ou_criar_conversa(
    cursor: psycopg.Cursor, usuario_id: UUID, conversa_id: str | None
) -> str:
    cursor.execute(
        "SELECT id FROM conversas_chat WHERE usuario_id = %s",
        (usuario_id,),
    )
    existente = cursor.fetchone()
    if existente is not None:
        if conversa_id is not None and conversa_id != existente["id"]:
            raise ErroDeApi(
                404, "conversa_nao_encontrada", "A conversa não foi encontrada."
            )
        return existente["id"]

    novo_id = conversa_id or f"c-{uuid4().hex}"
    if conversa_id is not None:
        cursor.execute(
            "SELECT usuario_id FROM conversas_chat WHERE id = %s",
            (conversa_id,),
        )
        proprietario = cursor.fetchone()
        if proprietario is not None and proprietario["usuario_id"] != usuario_id:
            raise ErroDeApi(
                404, "conversa_nao_encontrada", "A conversa não foi encontrada."
            )

    cursor.execute(
        """
        INSERT INTO conversas_chat (id, usuario_id)
        VALUES (%s, %s)
        ON CONFLICT (usuario_id) DO NOTHING
        RETURNING id
        """,
        (novo_id, usuario_id),
    )
    criada = cursor.fetchone()
    if criada is not None:
        return criada["id"]

    cursor.execute(
        "SELECT id FROM conversas_chat WHERE usuario_id = %s",
        (usuario_id,),
    )
    concorrente = cursor.fetchone()
    if concorrente is None:
        raise RuntimeError("Não foi possível criar a conversa do usuário.")
    if conversa_id is not None and conversa_id != concorrente["id"]:
        raise ErroDeApi(
            404, "conversa_nao_encontrada", "A conversa não foi encontrada."
        )
    return concorrente["id"]


def obter_id_da_conversa(
    conexao: psycopg.Connection, usuario_id: UUID, conversa_id: str | None
) -> str:
    with conexao.transaction(), conexao.cursor(row_factory=dict_row) as cursor:
        return _obter_ou_criar_conversa(cursor, usuario_id, conversa_id)


def _bloquear_conversa(
    cursor: psycopg.Cursor, usuario_id: UUID, conversa_id: str
) -> None:
    cursor.execute(
        """
        SELECT id FROM conversas_chat
        WHERE id = %s AND usuario_id = %s
        FOR UPDATE
        """,
        (conversa_id, usuario_id),
    )
    if cursor.fetchone() is None:
        raise RuntimeError("A conversa do usuário não foi encontrada para atualização.")


def _limitar_historico(cursor: psycopg.Cursor, conversa_id: str) -> None:
    cursor.execute(
        """
        DELETE FROM mensagens_chat
        WHERE conversa_id = %s
          AND id NOT IN (
              SELECT id FROM mensagens_chat
              WHERE conversa_id = %s
              ORDER BY id DESC
              LIMIT %s
          )
        """,
        (conversa_id, conversa_id, LIMITE_MENSAGENS_HISTORICO),
    )


def obter_historico(conexao: psycopg.Connection, usuario_id: UUID) -> HistoricoDoChat:
    with conexao.transaction(), conexao.cursor(row_factory=dict_row) as cursor:
        conversa_id = _obter_ou_criar_conversa(cursor, usuario_id, None)
        _bloquear_conversa(cursor, usuario_id, conversa_id)
        _limitar_historico(cursor, conversa_id)
        cursor.execute(
            """
            SELECT id, autor, texto, receitas, mostrar_nutricao
            FROM (
                SELECT id, autor, texto, receitas, mostrar_nutricao
                FROM mensagens_chat
                WHERE conversa_id = %s
                ORDER BY id DESC
                LIMIT %s
            ) recentes
            ORDER BY id
            """,
            (conversa_id, LIMITE_MENSAGENS_HISTORICO),
        )
        mensagens = [
            MensagemDeChat(
                id=linha["id"],
                autor=linha["autor"],
                texto=linha["texto"],
                receitas_citadas=linha["receitas"],
                mostrar_nutricao=linha["mostrar_nutricao"],
            )
            for linha in cursor.fetchall()
        ]
    return HistoricoDoChat(conversa_id=conversa_id, mensagens=mensagens)


def salvar_turno(
    conexao: psycopg.Connection,
    usuario_id: UUID,
    conversa_id: str,
    texto_usuario: str,
    resposta: RespostaDeChat,
    mostrar_nutricao: bool,
) -> None:
    texto_assistente = resposta.resposta.replace("**", "")
    with conexao.transaction(), conexao.cursor(row_factory=dict_row) as cursor:
        id_persistido = _obter_ou_criar_conversa(cursor, usuario_id, conversa_id)
        _bloquear_conversa(cursor, usuario_id, id_persistido)
        cursor.executemany(
            """
                INSERT INTO mensagens_chat
                    (conversa_id, autor, texto, receitas, mostrar_nutricao)
                VALUES (%s, %s, %s, %s, %s)
                """,
            [
                (
                    id_persistido,
                    "voce",
                    texto_usuario,
                    Jsonb([]),
                    False,
                ),
                (
                    id_persistido,
                    "assistente",
                    texto_assistente,
                    Jsonb(
                        [
                            receita.model_dump(mode="json")
                            for receita in resposta.receitas_citadas
                        ]
                    ),
                    mostrar_nutricao,
                ),
            ],
        )
        _limitar_historico(cursor, id_persistido)
