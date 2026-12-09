import getpass
import os

import psycopg
from pydantic import EmailStr, TypeAdapter

from app.servicos.contas import LEGACY_USER_ID, hash_senha


def main() -> None:
    email = str(
        TypeAdapter(EmailStr).validate_python(input("E-mail da conta inicial: "))
    )
    senha = getpass.getpass("Senha (mínimo 8 caracteres): ")
    confirmacao = getpass.getpass("Confirme a senha: ")
    if len(senha) < 8:
        raise ValueError("A senha deve ter ao menos 8 caracteres.")
    if senha != confirmacao:
        raise ValueError("As senhas não conferem.")

    with psycopg.connect(os.environ["DATABASE_URL"]) as conexao:
        atualizado = conexao.execute(
            """
            UPDATE usuarios
            SET email = %s, senha_hash = %s, ativo = TRUE
            WHERE id = %s AND ativo = FALSE
            RETURNING id
            """,
            (email.lower(), hash_senha(senha), LEGACY_USER_ID),
        ).fetchone()
        if atualizado is None:
            raise RuntimeError(
                "A conta inicial já foi configurada ou a migração 003 não foi aplicada."
            )
        conexao.execute(
            "INSERT INTO perfis_usuario (usuario_id) VALUES (%s)",
            (atualizado[0],),
        )
    print("Conta inicial configurada; os dados existentes foram preservados.")


if __name__ == "__main__":
    main()
