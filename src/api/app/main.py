from contextlib import asynccontextmanager

from fastapi import FastAPI, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.database import banco_disponivel
from app.erros import (
    ErroDeApi,
    tratar_dados_invalidos,
    tratar_erro_de_api,
    tratar_erro_http,
)
from app.mock import modo_mock
from app.modelos import Saude
from app.routers import auth, chat, despensa, notas, ocr, perfil, receitas
from app.seguranca import obter_chave_jwt
from app.servicos.chat import carregar_servico_de_chat
from app.servicos.ocr import carregar_servico_de_ocr

DESCRICAO = (
    "Contrato da API do gestor de despensa. Com a variável `MOCK=1`, todas as "
    "rotas respondem com os exemplos deste contrato, para o app e os agentes "
    "avançarem antes do backend."
)


@asynccontextmanager
async def ciclo_de_vida(aplicacao: FastAPI):
    obter_chave_jwt()
    aplicacao.state.ocr = None if modo_mock() else carregar_servico_de_ocr()
    aplicacao.state.chat = (
        None if modo_mock() else carregar_servico_de_chat(aplicacao.state.ocr)
    )
    yield


app = FastAPI(
    title="Gestor de Despensa API",
    version="0.1.0",
    description=DESCRICAO,
    lifespan=ciclo_de_vida,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8081"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_exception_handler(ErroDeApi, tratar_erro_de_api)
app.add_exception_handler(RequestValidationError, tratar_dados_invalidos)
app.add_exception_handler(StarletteHTTPException, tratar_erro_http)
for roteador in (
    auth.router,
    despensa.router,
    notas.router,
    ocr.router,
    chat.router,
    receitas.router,
    perfil.router,
):
    app.include_router(roteador)


@app.get("/health", response_model=Saude, tags=["infra"])
def health(response: Response) -> dict[str, str]:
    if not banco_disponivel():
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "erro", "banco": "indisponivel"}
    return {"status": "ok", "banco": "ok"}
