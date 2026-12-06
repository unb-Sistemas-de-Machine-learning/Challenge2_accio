from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, File, Response, UploadFile

from app.database import obter_conexao
from app.erros import RESPOSTAS_DE_ERRO
from app.mock import exemplo, modo_mock
from app.modelos import (
    ConfirmacaoDeNota,
    NotaConfirmada,
    NotaDescartada,
    RascunhoDeNota,
    StatusDaNota,
)
from app.seguranca import UsuarioAtual
from app.servicos import ingestao
from app.servicos.ocr import (
    ServicoDeOcr,
    exigir_imagem,
    ler_nota,
    obter_servico_de_ocr,
)

router = APIRouter(prefix="/notas", tags=["notas"])

Conexao = Annotated[psycopg.Connection | None, Depends(obter_conexao)]


@router.post(
    "",
    response_model=RascunhoDeNota,
    status_code=201,
    responses={
        **RESPOSTAS_DE_ERRO,
        200: {
            "model": RascunhoDeNota,
            "description": "Nota já enviada antes: nenhum rascunho novo é criado "
            "e `nota_repetida_id` aponta para a nota existente",
        },
    },
)
def enviar_nota(
    imagem: Annotated[UploadFile, File(description="Foto da nota (JPEG, PNG ou WebP)")],
    response: Response,
    conexao: Conexao,
    servico: Annotated[ServicoDeOcr | None, Depends(obter_servico_de_ocr)],
    usuario_id: UsuarioAtual,
) -> RascunhoDeNota:
    """Lê a nota com o OCR e cria um rascunho. Nada entra na despensa ainda."""
    exigir_imagem(imagem.content_type)
    if modo_mock():
        return exemplo(RascunhoDeNota)
    conteudo = imagem.file.read()
    nota, _ = ler_nota(servico, conteudo)
    rascunho = ingestao.registrar_leitura(conexao, usuario_id, conteudo, nota)
    if rascunho.repetida:
        response.status_code = 200
    return rascunho


@router.get("/{nota_id}", response_model=RascunhoDeNota, responses=RESPOSTAS_DE_ERRO)
def consultar_nota(
    nota_id: int, conexao: Conexao, usuario_id: UsuarioAtual
) -> RascunhoDeNota:
    if modo_mock():
        return exemplo(RascunhoDeNota).model_copy(update={"nota_id": nota_id})
    return ingestao.consultar(conexao, nota_id, usuario_id)


@router.post(
    "/{nota_id}/confirmar",
    response_model=NotaConfirmada,
    responses=RESPOSTAS_DE_ERRO,
)
def confirmar_nota(
    nota_id: int,
    confirmacao: ConfirmacaoDeNota,
    conexao: Conexao,
    usuario_id: UsuarioAtual,
) -> NotaConfirmada:
    """Grava os itens finais na despensa e registra o que o usuário corrigiu."""
    if modo_mock():
        resposta = exemplo(NotaConfirmada)
        itens_na_despensa = [
            resposta.itens_na_despensa[0].model_copy(
                update={
                    "id": indice,
                    "nome": item.descricao,
                    "nome_tbca": None,
                    "quantidade": item.quantidade,
                    "unidade": item.unidade,
                }
            )
            for indice, item in enumerate(confirmacao.itens, start=1)
        ]
        return resposta.model_copy(
            update={
                "nota_id": nota_id,
                "itens_na_despensa": itens_na_despensa,
                "correcoes_registradas": 0,
            }
        )
    return ingestao.confirmar(conexao, nota_id, usuario_id, confirmacao)


@router.post(
    "/{nota_id}/descartar",
    response_model=NotaDescartada,
    responses=RESPOSTAS_DE_ERRO,
)
def descartar_nota(
    nota_id: int, conexao: Conexao, usuario_id: UsuarioAtual
) -> NotaDescartada:
    if modo_mock():
        return NotaDescartada(nota_id=nota_id, status=StatusDaNota.DESCARTADA)
    return ingestao.descartar(conexao, nota_id, usuario_id)
