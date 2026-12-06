from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.modelos import Erro


class ErroDeApi(Exception):
    def __init__(
        self,
        status_http: int,
        codigo: str,
        detalhe: str,
        headers: dict[str, str] | None = None,
    ):
        self.status_http = status_http
        self.erro = Erro(codigo=codigo, detalhe=detalhe)
        self.headers = headers


def tratar_erro_de_api(_: Request, erro: ErroDeApi) -> JSONResponse:
    return JSONResponse(
        erro.erro.model_dump(),
        status_code=erro.status_http,
        headers=erro.headers,
    )


def tratar_dados_invalidos(_: Request, erro: RequestValidationError) -> JSONResponse:
    campos = "; ".join(
        f"{'.'.join(str(parte) for parte in e['loc'][1:])}: {e['msg']}"
        for e in erro.errors()
    )
    corpo = Erro(codigo="dados_invalidos", detalhe=campos)
    return JSONResponse(corpo.model_dump(), status_code=422)


RESPOSTAS_DE_ERRO = {
    401: {"model": Erro, "description": "Autenticação necessária ou token inválido"},
    404: {"model": Erro, "description": "Não encontrado"},
    409: {"model": Erro, "description": "Estado incompatível com a operação"},
    415: {"model": Erro, "description": "Tipo de arquivo não aceito"},
    422: {"model": Erro, "description": "Dados inválidos ou nota ilegível"},
    501: {"model": Erro, "description": "Serviço ainda não implementado"},
}
