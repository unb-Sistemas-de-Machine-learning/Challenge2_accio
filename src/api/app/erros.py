from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.modelos import Erro


def _mensagem_de_validacao(erro: dict) -> str:
    tipo = erro["type"]
    contexto = erro.get("ctx") or {}
    campo = str(erro["loc"][-1]) if erro.get("loc") else ""

    if campo == "email" and tipo == "value_error":
        return "informe um endereço de e-mail válido."
    if campo == "quantidade" and tipo == "value_error":
        return (
            "informe até 7 dígitos inteiros e 3 casas decimais (máximo: 9.999.999,999)."
        )
    if tipo == "string_too_short":
        minimo = contexto.get("min_length")
        return (
            f"deve conter pelo menos {minimo} caracteres."
            if minimo is not None
            else "texto muito curto."
        )
    if tipo == "string_too_long":
        maximo = contexto.get("max_length")
        return (
            f"deve conter no máximo {maximo} caracteres."
            if maximo is not None
            else "texto muito longo."
        )
    if tipo == "missing":
        return "campo obrigatório."
    if tipo == "greater_than":
        return f"deve ser maior que {contexto.get('gt')}."
    if tipo == "greater_than_equal":
        return f"deve ser maior ou igual a {contexto.get('ge')}."
    if tipo == "less_than":
        return f"deve ser menor que {contexto.get('lt')}."
    if tipo == "less_than_equal":
        if campo == "quantidade":
            return (
                "informe até 7 dígitos inteiros e 3 casas decimais "
                "(máximo: 9.999.999,999)."
            )
        return f"deve ser menor ou igual a {contexto.get('le')}."
    if tipo == "int_parsing":
        return "informe um número inteiro válido."
    if tipo == "float_parsing":
        return "informe um número válido."
    if tipo in {"enum", "literal_error"}:
        return "escolha um valor permitido."
    if tipo == "string_pattern_mismatch":
        return "o formato informado é inválido."
    return "o valor informado é inválido."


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
    campos = "\n".join(
        f"{'.'.join(str(parte) for parte in e['loc'][1:])}: {_mensagem_de_validacao(e)}"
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
