from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, status

from app.database import obter_conexao_de_conta
from app.erros import RESPOSTAS_DE_ERRO, ErroDeApi
from app.modelos import ContaPublica, CredenciaisDeConta, SessaoDeConta
from app.seguranca import (
    DURACAO_TOKEN_SEGUNDOS,
    UsuarioAtual,
    criar_token_de_acesso,
    obter_chave_jwt,
)
from app.servicos import contas
from app.servicos.contas import ContaAutenticada

router = APIRouter(prefix="/auth", tags=["autenticacao"])

ConexaoDeConta = Annotated[psycopg.Connection, Depends(obter_conexao_de_conta)]


def _sessao(usuario: ContaAutenticada) -> SessaoDeConta:
    return SessaoDeConta(
        access_token=criar_token_de_acesso(usuario["id"]),
        expires_in=DURACAO_TOKEN_SEGUNDOS,
        usuario=ContaPublica.model_validate(usuario),
    )


@router.post(
    "/cadastro",
    response_model=SessaoDeConta,
    status_code=status.HTTP_201_CREATED,
    responses={**RESPOSTAS_DE_ERRO, 409: {"description": "E-mail já cadastrado"}},
)
def cadastrar_conta(
    credenciais: CredenciaisDeConta, conexao: ConexaoDeConta
) -> SessaoDeConta:
    obter_chave_jwt()
    usuario = contas.criar_conta(conexao, str(credenciais.email), credenciais.senha)
    return _sessao(usuario)


@router.post(
    "/login",
    response_model=SessaoDeConta,
    responses={**RESPOSTAS_DE_ERRO, 401: {"description": "Credenciais inválidas"}},
)
def entrar(credenciais: CredenciaisDeConta, conexao: ConexaoDeConta) -> SessaoDeConta:
    obter_chave_jwt()
    usuario = contas.autenticar(conexao, str(credenciais.email), credenciais.senha)
    return _sessao(usuario)


@router.get("/me", response_model=ContaPublica, responses=RESPOSTAS_DE_ERRO)
def conta_atual(usuario_id: UsuarioAtual, conexao: ConexaoDeConta) -> ContaPublica:
    linha = conexao.execute(
        "SELECT id, email FROM usuarios WHERE id = %s AND ativo",
        (usuario_id,),
    ).fetchone()
    if linha is None:
        raise ErroDeApi(401, "conta_indisponivel", "A conta não está disponível.")
    return ContaPublica(id=linha[0], email=linha[1])
