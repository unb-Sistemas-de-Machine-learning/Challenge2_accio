import secrets
from typing import TypedDict
from uuid import UUID

import psycopg
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row

from app.erros import ErroDeApi

LEGACY_USER_ID = UUID("00000000-0000-0000-0000-000000000001")
_PASSWORD_HASHER = PasswordHasher()
_HASH_DUMMY = _PASSWORD_HASHER.hash(secrets.token_urlsafe(32))


class ContaAutenticada(TypedDict):
    id: UUID
    email: str


def hash_senha(senha: str) -> str:
    return _PASSWORD_HASHER.hash(senha)


def _senha_correta(hash_guardado: str, senha: str) -> bool:
    try:
        return _PASSWORD_HASHER.verify(hash_guardado, senha)
    except VerificationError:
        return False


def criar_conta(
    conexao: psycopg.Connection, email: str, senha: str
) -> ContaAutenticada:
    try:
        with conexao.transaction():
            usuario = conexao.execute(
                """
                INSERT INTO usuarios (id, email, senha_hash)
                VALUES (gen_random_uuid(), %s, %s)
                RETURNING id, email
                """,
                (email.strip().lower(), hash_senha(senha)),
            ).fetchone()
            conexao.execute(
                "INSERT INTO perfis_usuario (usuario_id) VALUES (%s)",
                (usuario[0],),
            )
    except UniqueViolation as erro:
        raise ErroDeApi(
            409, "conta_existente", "Já existe uma conta com este e-mail."
        ) from erro
    return {"id": usuario[0], "email": usuario[1]}


def autenticar(conexao: psycopg.Connection, email: str, senha: str) -> ContaAutenticada:
    with conexao.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            "SELECT id, email, senha_hash, ativo FROM usuarios WHERE email = %s",
            (email.strip().lower(),),
        )
        usuario = cursor.fetchone()

    hash_guardado = (
        usuario["senha_hash"]
        if usuario and usuario["ativo"] and usuario["senha_hash"]
        else _HASH_DUMMY
    )
    senha_correta = _senha_correta(hash_guardado, senha)
    if not usuario or not usuario["ativo"] or not senha_correta:
        raise ErroDeApi(401, "credenciais_invalidas", "E-mail ou senha inválidos.")
    return {"id": usuario["id"], "email": usuario["email"]}
