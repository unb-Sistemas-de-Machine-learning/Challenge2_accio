import math
import re
from datetime import date

from pydantic import BaseModel, Field, ValidationError

from gerador.esquema import Nota, Unidade

TOKEN_DE_TAREFA = "<s_nota>"
SEPARADOR_DE_ITENS = "<sep/>"
CAMPOS_DA_NOTA = ("data", "itens", "chave_acesso")
CAMPOS_DO_ITEM = ("descricao", "quantidade", "unidade")


class ItemNotaIncompleta(BaseModel):
    descricao: str | None = Field(None, min_length=1)
    quantidade: float | None = Field(None, gt=0)
    unidade: Unidade


class NotaIncompleta(BaseModel):
    data: date
    itens: list[ItemNotaIncompleta] = Field(min_length=1)
    chave_acesso: str | None = None


def tokens_especiais() -> list[str]:
    campos = [*CAMPOS_DA_NOTA, *CAMPOS_DO_ITEM]
    abertura_e_fechamento = [t for c in campos for t in (f"<s_{c}>", f"</s_{c}>")]
    return [TOKEN_DE_TAREFA, SEPARADOR_DE_ITENS, *abertura_e_fechamento]


def _campo(nome: str, valor: object) -> str:
    texto = format(valor, "g") if isinstance(valor, float) else str(valor)
    return f"<s_{nome}>{texto}</s_{nome}>"


def nota_para_tokens(rotulo: dict) -> str:
    itens = SEPARADOR_DE_ITENS.join(
        "".join(_campo(campo, item[campo]) for campo in CAMPOS_DO_ITEM)
        for item in rotulo["itens"]
    )
    partes = [_campo("data", rotulo["data"]), f"<s_itens>{itens}</s_itens>"]
    if rotulo.get("chave_acesso"):
        partes.append(_campo("chave_acesso", rotulo["chave_acesso"]))
    return "".join(partes)


def _extrair(texto: str, campo: str) -> str | None:
    achado = re.search(rf"<s_{campo}>(.*?)</s_{campo}>", texto, re.DOTALL)
    return achado.group(1).strip() if achado else None


def tokens_para_nota(texto: str) -> dict | None:
    data = _extrair(texto, "data")
    bloco_de_itens = _extrair(texto, "itens")
    if data is None or bloco_de_itens is None:
        return None
    itens = []
    for bloco in bloco_de_itens.split(SEPARADOR_DE_ITENS):
        item = {campo: _extrair(bloco, campo) for campo in CAMPOS_DO_ITEM}
        if None in item.values():
            return None
        itens.append(item)
    nota = {"data": data, "itens": itens}
    chave_acesso = _extrair(texto, "chave_acesso")
    if chave_acesso is not None:
        nota["chave_acesso"] = chave_acesso
    return nota


def _com_formato_do_cupom_corrigido(nota: dict) -> dict:
    itens = [
        {
            **item,
            "quantidade": item["quantidade"].replace(",", "."),
            "unidade": item["unidade"].upper(),
        }
        for item in nota["itens"]
    ]
    return {**nota, "itens": itens}


def _sem_chave_de_acesso(nota: dict) -> dict:
    return {campo: valor for campo, valor in nota.items() if campo != "chave_acesso"}


def _candidatas(nota: dict, tolerante: bool) -> list[dict]:
    if not tolerante:
        return [nota]
    corrigida = _com_formato_do_cupom_corrigido(nota)
    return [corrigida, _sem_chave_de_acesso(corrigida)]


def validar_saida(texto: str, tolerante: bool = True) -> Nota | None:
    nota = tokens_para_nota(texto)
    if nota is None:
        return None
    for candidata in _candidatas(nota, tolerante):
        try:
            return Nota.model_validate(candidata)
        except ValidationError:
            continue
    return None


def validar_saida_incompleta(texto: str) -> NotaIncompleta | None:
    data = _extrair(texto, "data")
    bloco_de_itens = _extrair(texto, "itens")
    if data is None or bloco_de_itens is None:
        return None

    itens = []
    for bloco in bloco_de_itens.split(SEPARADOR_DE_ITENS):
        unidade = _extrair(bloco, "unidade")
        if unidade is None:
            return None

        descricao = _extrair(bloco, "descricao")
        descricao = descricao.strip() if descricao else None
        quantidade_texto = _extrair(bloco, "quantidade")
        try:
            quantidade = (
                float(quantidade_texto.replace(",", "."))
                if quantidade_texto
                else None
            )
        except ValueError:
            quantidade = None
        if quantidade is not None and (
            not math.isfinite(quantidade) or quantidade <= 0
        ):
            quantidade = None

        itens.append(
            {
                "descricao": descricao or None,
                "quantidade": quantidade,
                "unidade": unidade.upper(),
            }
        )

    chave = _extrair(texto, "chave_acesso")
    if chave is not None:
        chave = re.sub(r"\s", "", chave)
        if not (chave.isdigit() and len(chave) == 44):
            chave = None

    try:
        return NotaIncompleta.model_validate(
            {"data": data, "itens": itens, "chave_acesso": chave}
        )
    except ValidationError:
        return None


def motivo_da_invalidez(texto: str) -> str | None:
    nota = tokens_para_nota(texto)
    if nota is None:
        return "estrutura incompleta: faltam tags ou campos"
    try:
        Nota.model_validate(_candidatas(nota, tolerante=True)[-1])
    except ValidationError as erro:
        return "; ".join(
            f"{'.'.join(str(parte) for parte in e['loc'])}: {e['msg']}"
            for e in erro.errors()[:3]
        )
    return None
