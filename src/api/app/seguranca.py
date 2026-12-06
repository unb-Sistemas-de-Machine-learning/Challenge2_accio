import os
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError

from app.erros import ErroDeApi

ALGORITMO_JWT = "HS256"
EMISSOR_JWT = "gestor-despensa-api"
DURACAO_TOKEN_SEGUNDOS = 60 * 60
bearer = HTTPBearer(auto_error=False)


def obter_chave_jwt() -> str:
    chave = os.getenv("JWT_SECRET_KEY", "")
    if len(chave) < 32:
        raise RuntimeError("JWT_SECRET_KEY deve ter ao menos 32 caracteres.")
    return chave


def criar_token_de_acesso(usuario_id: UUID) -> str:
    agora = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": str(usuario_id),
            "iss": EMISSOR_JWT,
            "iat": agora,
            "exp": agora + timedelta(seconds=DURACAO_TOKEN_SEGUNDOS),
        },
        obter_chave_jwt(),
        algorithm=ALGORITMO_JWT,
    )


def exigir_usuario(
    credenciais: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> UUID:
    cabecalho = {"WWW-Authenticate": "Bearer"}
    if credenciais is None or credenciais.scheme.lower() != "bearer":
        raise ErroDeApi(
            401, "nao_autenticado", "Entre na sua conta para continuar.", cabecalho
        )
    try:
        dados = jwt.decode(
            credenciais.credentials,
            obter_chave_jwt(),
            algorithms=[ALGORITMO_JWT],
            issuer=EMISSOR_JWT,
            options={"require": ["exp", "iat", "iss", "sub"]},
        )
        return UUID(dados["sub"])
    except (InvalidTokenError, ValueError, KeyError) as erro:
        raise ErroDeApi(
            401,
            "token_invalido",
            "A sessão expirou ou o token é inválido. Entre novamente.",
            cabecalho,
        ) from erro


UsuarioAtual = Annotated[UUID, Depends(exigir_usuario)]
