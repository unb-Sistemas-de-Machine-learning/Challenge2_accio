import re

from pydantic import ValidationError

from gerador.esquema import Nota

TOKEN_DE_TAREFA = "<s_nota>"
SEPARADOR_DE_ITENS = "<sep/>"
CAMPOS_DA_NOTA = ("data", "itens", "chave_acesso")
CAMPOS_DO_ITEM = ("descricao", "quantidade", "unidade")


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


def _com_virgula_decimal_corrigida(nota: dict) -> dict:
    itens = [
        {**item, "quantidade": item["quantidade"].replace(",", ".")}
        for item in nota["itens"]
    ]
    return {**nota, "itens": itens}


def _sem_chave_de_acesso(nota: dict) -> dict:
    return {campo: valor for campo, valor in nota.items() if campo != "chave_acesso"}


def validar_saida(texto: str, tolerante: bool = True) -> Nota | None:
    nota = tokens_para_nota(texto)
    if nota is None:
        return None
    candidatas = [nota]
    if tolerante:
        corrigida = _com_virgula_decimal_corrigida(nota)
        candidatas = [corrigida, _sem_chave_de_acesso(corrigida)]
    for candidata in candidatas:
        try:
            return Nota.model_validate(candidata)
        except ValidationError:
            continue
    return None
