from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends

from app.database import obter_conexao_de_conta
from app.erros import RESPOSTAS_DE_ERRO
from app.modelos import PerfilDoUsuario
from app.seguranca import UsuarioAtual
from app.servicos import perfil

router = APIRouter(prefix="/perfil", tags=["perfil"])

ConexaoDeConta = Annotated[psycopg.Connection, Depends(obter_conexao_de_conta)]


@router.get("", response_model=PerfilDoUsuario, responses=RESPOSTAS_DE_ERRO)
def consultar_perfil(
    usuario_id: UsuarioAtual, conexao: ConexaoDeConta
) -> PerfilDoUsuario:
    return perfil.consultar(conexao, usuario_id)


@router.put("", response_model=PerfilDoUsuario, responses=RESPOSTAS_DE_ERRO)
def atualizar_perfil(
    dados: PerfilDoUsuario,
    usuario_id: UsuarioAtual,
    conexao: ConexaoDeConta,
) -> PerfilDoUsuario:
    return perfil.atualizar(conexao, usuario_id, dados)
