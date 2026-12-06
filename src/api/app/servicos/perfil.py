from uuid import UUID

import psycopg
from psycopg.types.json import Jsonb

from app.modelos import PerfilDoUsuario


def consultar(conexao: psycopg.Connection, usuario_id: UUID) -> PerfilDoUsuario:
    linha = conexao.execute(
        """
        SELECT perfil, aversoes_alergias, preferencias
        FROM perfis_usuario
        WHERE usuario_id = %s
        """,
        (usuario_id,),
    ).fetchone()
    if linha is None:
        return PerfilDoUsuario()
    return PerfilDoUsuario(
        perfil=linha[0],
        aversoes_alergias=linha[1],
        preferencias=linha[2],
    )


def atualizar(
    conexao: psycopg.Connection,
    usuario_id: UUID,
    perfil: PerfilDoUsuario,
) -> PerfilDoUsuario:
    conexao.execute(
        """
        INSERT INTO perfis_usuario
            (usuario_id, perfil, aversoes_alergias, preferencias, atualizado_em)
        VALUES (%s, %s, %s, %s, now())
        ON CONFLICT (usuario_id) DO UPDATE SET
            perfil = EXCLUDED.perfil,
            aversoes_alergias = EXCLUDED.aversoes_alergias,
            preferencias = EXCLUDED.preferencias,
            atualizado_em = now()
        """,
        (
            usuario_id,
            perfil.perfil,
            Jsonb(perfil.aversoes_alergias),
            Jsonb(perfil.preferencias),
        ),
    )
    return perfil
