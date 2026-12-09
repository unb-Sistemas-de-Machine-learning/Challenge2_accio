from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.modelos import Erro


def _numero(valor) -> str:
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)
    return str(valor).replace(".", ",")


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
        return f"deve ser maior que {_numero(contexto.get('gt'))}."
    if tipo == "greater_than_equal":
        return f"deve ser maior ou igual a {_numero(contexto.get('ge'))}."
    if tipo == "less_than":
        return f"deve ser menor que {_numero(contexto.get('lt'))}."
    if tipo == "less_than_equal":
        if campo == "quantidade":
            return (
                "informe até 7 dígitos inteiros e 3 casas decimais "
                "(máximo: 9.999.999,999)."
            )
        return f"deve ser menor ou igual a {_numero(contexto.get('le'))}."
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


ROTULOS_DOS_CAMPOS = {
    "email": "E-mail",
    "senha": "Senha",
    "nome": "Nome",
    "quantidade": "Quantidade",
    "unidade": "Unidade",
    "descricao": "Descrição",
    "data": "Data",
    "chave_acesso": "Chave de acesso",
    "mensagem": "Mensagem",
    "perfil": "Perfil",
    "aversoes_alergias": "Alergias",
    "preferencias": "Preferências",
    "itens": "Itens",
    "arquivo": "Foto da nota",
}


def _rotulo_do_campo(local: tuple) -> str:
    partes = []
    for parte in local[1:]:
        if isinstance(parte, int):
            partes.append(f"item {parte + 1}")
        else:
            partes.append(ROTULOS_DOS_CAMPOS.get(parte, parte.replace("_", " ")))
    if not partes:
        return ""
    texto = ", ".join(p.lower() if i else p for i, p in enumerate(partes))
    return texto[0].upper() + texto[1:]


def tratar_dados_invalidos(_: Request, erro: RequestValidationError) -> JSONResponse:
    linhas = []
    for e in erro.errors():
        if e["type"] == "json_invalid":
            linhas.append("Os dados enviados não estão num formato válido.")
            continue
        rotulo = _rotulo_do_campo(e["loc"])
        mensagem = _mensagem_de_validacao(e)
        linhas.append(f"{rotulo}: {mensagem}" if rotulo else mensagem.capitalize())
    corpo = Erro(codigo="dados_invalidos", detalhe="\n".join(dict.fromkeys(linhas)))
    return JSONResponse(corpo.model_dump(), status_code=422)


INDISPONIVEL = "Isso não está funcionando agora. Seus dados estão seguros; tente de novo mais tarde."
MENSAGENS_HTTP = {404: INDISPONIVEL, 405: INDISPONIVEL}


def tratar_erro_http(_: Request, erro: StarletteHTTPException) -> JSONResponse:
    detalhe = MENSAGENS_HTTP.get(
        erro.status_code, "Não foi possível concluir o pedido."
    )
    corpo = Erro(codigo=f"http_{erro.status_code}", detalhe=detalhe)
    return JSONResponse(
        corpo.model_dump(),
        status_code=erro.status_code,
        headers=getattr(erro, "headers", None),
    )


RESPOSTAS_DE_ERRO = {
    401: {"model": Erro, "description": "Autenticação necessária ou token inválido"},
    404: {"model": Erro, "description": "Não encontrado"},
    409: {"model": Erro, "description": "Estado incompatível com a operação"},
    415: {"model": Erro, "description": "Tipo de arquivo não aceito"},
    422: {"model": Erro, "description": "Dados inválidos ou nota ilegível"},
    501: {"model": Erro, "description": "Serviço ainda não implementado"},
}
