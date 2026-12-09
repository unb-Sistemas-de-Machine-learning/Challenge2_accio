import re
import unicodedata
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.erros import ErroDeApi
from app.modelos import (
    IngredienteDescontado,
    IngredienteIgnorado,
    ReceitaCitada,
    ResultadoDeDesconto,
    Unidade,
    UtilizacaoDeReceita,
)

LIMITE_DE_RECEITAS_RECENTES = 7
PRECISAO_DA_DESPENSA = Decimal("0.001")
QUANTIDADE = re.compile(
    r"^\s*(?P<valor>\d+\s+\d+/\d+|\d+/\d+|\d+(?:[.,]\d+)?)\s*(?P<unidade>.*?)\s*$"
)
QUANTIDADE_ENTRE_PARENTESES = re.compile(r"\(([^()]*)\)")

UNIDADES_RECEITA = {
    "g": ("massa", Decimal(1)),
    "gram": ("massa", Decimal(1)),
    "grams": ("massa", Decimal(1)),
    "kg": ("massa", Decimal(1000)),
    "kilogram": ("massa", Decimal(1000)),
    "kilograms": ("massa", Decimal(1000)),
    "ml": ("volume", Decimal(1)),
    "milliliter": ("volume", Decimal(1)),
    "milliliters": ("volume", Decimal(1)),
    "l": ("volume", Decimal(1000)),
    "liter": ("volume", Decimal(1000)),
    "liters": ("volume", Decimal(1000)),
    "litre": ("volume", Decimal(1000)),
    "litres": ("volume", Decimal(1000)),
    "un": ("contagem", Decimal(1)),
    "unidade": ("contagem", Decimal(1)),
    "unidades": ("contagem", Decimal(1)),
    "unit": ("contagem", Decimal(1)),
    "units": ("contagem", Decimal(1)),
    "piece": ("contagem", Decimal(1)),
    "pieces": ("contagem", Decimal(1)),
    "pct": ("pacote", Decimal(1)),
    "package": ("pacote", Decimal(1)),
    "packages": ("pacote", Decimal(1)),
    "packet": ("pacote", Decimal(1)),
    "packets": ("pacote", Decimal(1)),
    "cx": ("caixa", Decimal(1)),
    "box": ("caixa", Decimal(1)),
    "boxes": ("caixa", Decimal(1)),
    "carton": ("caixa", Decimal(1)),
    "cartons": ("caixa", Decimal(1)),
}
UNIDADES_DESPENSA = {
    Unidade.G: ("massa", Decimal(1)),
    Unidade.KG: ("massa", Decimal(1000)),
    Unidade.ML: ("volume", Decimal(1)),
    Unidade.L: ("volume", Decimal(1000)),
    Unidade.UN: ("contagem", Decimal(1)),
    Unidade.PCT: ("pacote", Decimal(1)),
    Unidade.CX: ("caixa", Decimal(1)),
}


def _uso(linha: dict) -> UtilizacaoDeReceita:
    desconto = linha["desconto"]
    return UtilizacaoDeReceita(
        id=linha["id"],
        usada_em=linha["usada_em"],
        receita=ReceitaCitada.model_validate(linha["receita"]),
        mostrar_nutricao=linha["mostrar_nutricao"],
        desconto=(ResultadoDeDesconto.model_validate(desconto) if desconto else None),
    )


def _uso_nao_encontrado(uso_id: int) -> ErroDeApi:
    return ErroDeApi(
        404,
        "receita_nao_encontrada",
        f"Não existe utilização de receita com o id {uso_id}.",
    )


def registrar(
    conexao: psycopg.Connection,
    usuario_id: UUID,
    receita: ReceitaCitada,
    mostrar_nutricao: bool,
) -> UtilizacaoDeReceita:
    with conexao.transaction():
        with conexao.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                INSERT INTO receitas_usadas
                    (usuario_id, receita_id, receita, mostrar_nutricao)
                VALUES (%s, %s, %s, %s)
                RETURNING id, usada_em, receita, mostrar_nutricao, desconto
                """,
                (
                    usuario_id,
                    receita.id,
                    Jsonb(receita.model_dump(mode="json")),
                    mostrar_nutricao,
                ),
            )
            linha = cursor.fetchone()
        conexao.execute(
            """
            DELETE FROM receitas_usadas
            WHERE usuario_id = %s
              AND id NOT IN (
                  SELECT id FROM receitas_usadas
                  WHERE usuario_id = %s
                  ORDER BY usada_em DESC, id DESC
                  LIMIT %s
              )
            """,
            (usuario_id, usuario_id, LIMITE_DE_RECEITAS_RECENTES),
        )
    return _uso(linha)


def listar(conexao: psycopg.Connection, usuario_id: UUID) -> list[UtilizacaoDeReceita]:
    with conexao.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            """
            SELECT id, usada_em, receita, mostrar_nutricao, desconto
            FROM receitas_usadas
            WHERE usuario_id = %s
            ORDER BY usada_em DESC, id DESC
            LIMIT %s
            """,
            (usuario_id, LIMITE_DE_RECEITAS_RECENTES),
        )
        return [_uso(linha) for linha in cursor.fetchall()]


def _normalizar_nome(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto.casefold())
    sem_acentos = "".join(
        caractere for caractere in texto if not unicodedata.combining(caractere)
    )
    return " ".join(re.sub(r"[^\w]+", " ", sem_acentos).split())


def _decimal(texto: str) -> Decimal:
    texto = texto.replace(",", ".").strip()
    if "/" in texto:
        fracao = Fraction(texto)
        return Decimal(fracao.numerator) / Decimal(fracao.denominator)
    return Decimal(texto)


def _interpretar_quantidade(texto: str) -> tuple[Decimal, str] | None:
    candidatos = QUANTIDADE_ENTRE_PARENTESES.findall(texto)
    candidatos.append(texto)
    for candidato in candidatos:
        resultado = QUANTIDADE.fullmatch(candidato)
        if resultado is None:
            continue
        try:
            quantidade = _decimal(resultado["valor"])
        except (InvalidOperation, ZeroDivisionError, ValueError):
            continue
        unidade = _normalizar_nome(resultado["unidade"]).replace(" ", "")
        if Decimal(0) < quantidade <= Decimal(9999999) and unidade in UNIDADES_RECEITA:
            return quantidade, unidade
    return None


def _para_unidade_da_despensa(
    quantidade: Decimal, unidade_receita: str, unidade_despensa: Unidade
) -> Decimal | None:
    grupo_receita, fator_receita = UNIDADES_RECEITA[unidade_receita]
    grupo_despensa, fator_despensa = UNIDADES_DESPENSA[unidade_despensa]
    if grupo_receita != grupo_despensa:
        return None
    convertida = quantidade * fator_receita / fator_despensa
    arredondada = convertida.quantize(PRECISAO_DA_DESPENSA)
    if arredondada <= 0 or arredondada != convertida:
        return None
    return arredondada


def _itens_da_despensa(
    conexao: psycopg.Connection, usuario_id: UUID, bloquear: bool
) -> list[dict]:
    trava = " FOR UPDATE" if bloquear else ""
    with conexao.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            f"""
            SELECT id, nome, nome_tbca, quantidade, unidade
            FROM itens_despensa
            WHERE usuario_id = %s
            ORDER BY id{trava}
            """,
            (usuario_id,),
        )
        return cursor.fetchall()


def _calcular_desconto(
    receita: ReceitaCitada, itens_despensa: list[dict]
) -> tuple[ResultadoDeDesconto, dict[int, Decimal]]:
    descontos: dict[int, dict] = {}
    ignorados: list[IngredienteIgnorado] = []
    for ingrediente in receita.ingredientes_que_tenho:
        nome = ingrediente.nome.strip()
        quantidade = _interpretar_quantidade(ingrediente.quantidade)
        if quantidade is None:
            ignorados.append(
                IngredienteIgnorado(
                    nome=nome, motivo="quantidade_ou_unidade_nao_compativel"
                )
            )
            continue

        nome_normalizado = _normalizar_nome(nome)
        correspondencias = [
            item
            for item in itens_despensa
            if nome_normalizado
            in {
                _normalizar_nome(item["nome"]),
                _normalizar_nome(item["nome_tbca"] or ""),
            }
        ]
        if not correspondencias:
            ignorados.append(
                IngredienteIgnorado(nome=nome, motivo="nao_encontrado_na_despensa")
            )
            continue
        if len(correspondencias) > 1:
            ignorados.append(
                IngredienteIgnorado(nome=nome, motivo="correspondencia_ambigua")
            )
            continue

        item = correspondencias[0]
        quantidade_convertida = _para_unidade_da_despensa(
            quantidade[0], quantidade[1], Unidade(item["unidade"])
        )
        if quantidade_convertida is None:
            ignorados.append(
                IngredienteIgnorado(nome=nome, motivo="unidade_nao_compativel")
            )
            continue

        desconto = descontos.setdefault(
            item["id"],
            {
                "item": item,
                "quantidade": Decimal(0),
                "nomes": [],
            },
        )
        desconto["quantidade"] += quantidade_convertida
        desconto["nomes"].append(nome)

    itens_descontados: list[IngredienteDescontado] = []
    quantidades_por_id: dict[int, Decimal] = {}
    for item_id, desconto in descontos.items():
        item = desconto["item"]
        necessaria = desconto["quantidade"]
        disponivel = Decimal(str(item["quantidade"]))
        if disponivel < necessaria:
            ignorados.extend(
                IngredienteIgnorado(
                    nome=nome, motivo="quantidade_insuficiente_na_despensa"
                )
                for nome in desconto["nomes"]
            )
            continue
        restante = disponivel - necessaria
        quantidades_por_id[item_id] = restante
        itens_descontados.append(
            IngredienteDescontado(
                item_despensa_id=item_id,
                nome=item["nome"],
                quantidade_descontada=float(necessaria),
                quantidade_restante=float(restante),
                unidade=Unidade(item["unidade"]),
            )
        )
    return (
        ResultadoDeDesconto(descontados=itens_descontados, ignorados=ignorados),
        quantidades_por_id,
    )


def previsualizar_desconto(
    conexao: psycopg.Connection, uso_id: int, usuario_id: UUID
) -> ResultadoDeDesconto:
    with conexao.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            """
            SELECT receita, desconto FROM receitas_usadas
            WHERE id = %s AND usuario_id = %s
            """,
            (uso_id, usuario_id),
        )
        linha = cursor.fetchone()
    if linha is None:
        raise _uso_nao_encontrado(uso_id)
    if linha["desconto"] is not None:
        return ResultadoDeDesconto.model_validate(linha["desconto"])
    resultado, _ = _calcular_desconto(
        ReceitaCitada.model_validate(linha["receita"]),
        _itens_da_despensa(conexao, usuario_id, bloquear=False),
    )
    return resultado


def descontar(
    conexao: psycopg.Connection, uso_id: int, usuario_id: UUID
) -> ResultadoDeDesconto:
    with conexao.transaction():
        with conexao.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT receita, desconto FROM receitas_usadas
                WHERE id = %s AND usuario_id = %s
                FOR UPDATE
                """,
                (uso_id, usuario_id),
            )
            linha = cursor.fetchone()
        if linha is None:
            raise _uso_nao_encontrado(uso_id)
        if linha["desconto"] is not None:
            return ResultadoDeDesconto.model_validate(linha["desconto"])

        resultado, restantes = _calcular_desconto(
            ReceitaCitada.model_validate(linha["receita"]),
            _itens_da_despensa(conexao, usuario_id, bloquear=True),
        )
        for item_id, quantidade in restantes.items():
            if quantidade == 0:
                conexao.execute(
                    "DELETE FROM itens_despensa WHERE id = %s AND usuario_id = %s",
                    (item_id, usuario_id),
                )
            else:
                conexao.execute(
                    """
                    UPDATE itens_despensa
                    SET quantidade = %s, atualizado_em = now()
                    WHERE id = %s AND usuario_id = %s
                    """,
                    (quantidade, item_id, usuario_id),
                )
        conexao.execute(
            "UPDATE receitas_usadas SET desconto = %s WHERE id = %s AND usuario_id = %s",
            (Jsonb(resultado.model_dump(mode="json")), uso_id, usuario_id),
        )
    return resultado
