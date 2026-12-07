import hashlib
from decimal import Decimal
from uuid import UUID

import psycopg
from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.erros import ErroDeApi
from app.modelos import (
    ConfirmacaoDeNota,
    ItemLido,
    NotaConfirmada,
    NotaDescartada,
    NotaLida,
    NovoItemDespensa,
    RascunhoDeNota,
    StatusDaNota,
)
from app.servicos import despensa, porteiro

TAMANHO_DA_CHAVE = 44
TOLERANCIA_DA_CHAVE = 4
QUANTIDADE_MINIMA = Decimal("0.001")
QUANTIDADE_MAXIMA = Decimal(9999999)


def calcular_hash(conteudo: bytes) -> str:
    return hashlib.sha256(conteudo).hexdigest()


def calcular_impressao(nota: NotaLida) -> str:
    linhas = []
    for item in nota.itens:
        descricao = " ".join((item.descricao or "").upper().split())
        quantidade = "" if item.quantidade is None else f"{item.quantidade:g}"
        linhas.append(f"{descricao}|{quantidade}|{item.unidade}")
    linhas.sort()
    return hashlib.sha256("\n".join(linhas).encode("utf-8")).hexdigest()


def _nota_nao_encontrada(nota_id: int) -> ErroDeApi:
    return ErroDeApi(404, "nota_nao_encontrada", f"Não existe nota com o id {nota_id}.")


def _exigir_itens_gravaveis(nota: NotaLida) -> None:
    for item in nota.itens:
        quantidade = (
            Decimal(str(item.quantidade)) if item.quantidade is not None else None
        )
        if quantidade is not None and not (
            QUANTIDADE_MINIMA <= quantidade <= QUANTIDADE_MAXIMA
        ):
            raise ErroDeApi(
                422,
                "nota_ilegivel",
                f"Quantidade fora do possível em '{item.descricao}': {item.quantidade}.",
            )
        if item.descricao is not None and not item.descricao.strip():
            raise ErroDeApi(422, "nota_ilegivel", "Há item sem descrição.")


def _buscar_repetida(
    conexao: psycopg.Connection,
    usuario_id: UUID,
    chave: str | None,
    hash_imagem: str,
    data,
    impressao: str,
) -> int | None:
    consultas: list[tuple[str, tuple]] = []
    if chave:
        consultas.append(
            (
                """
                SELECT id FROM notas
                WHERE usuario_id = %s AND status <> 'descartada'
                  AND chave_acesso IS NOT NULL
                  AND (
                      SELECT count(*) FROM generate_series(1, %s) AS posicao
                      WHERE substr(chave_acesso, posicao, 1) <> substr(%s, posicao, 1)
                  ) <= %s
                ORDER BY id LIMIT 1
                """,
                (usuario_id, TAMANHO_DA_CHAVE, chave, TOLERANCIA_DA_CHAVE),
            )
        )
    consultas.append(
        (
            """
            SELECT id FROM notas
            WHERE usuario_id = %s AND hash_imagem = %s AND status <> 'descartada'
            """,
            (usuario_id, hash_imagem),
        )
    )
    if data:
        consultas.append(
            (
                """
                SELECT id FROM notas
                WHERE usuario_id = %s AND data = %s AND impressao_itens = %s
                  AND status <> 'descartada'
                ORDER BY id LIMIT 1
                """,
                (usuario_id, data, impressao),
            )
        )
    for sql, parametros in consultas:
        linha = conexao.execute(sql, parametros).fetchone()
        if linha:
            return linha[0]
    return None


def _marcar_repetida(
    conexao: psycopg.Connection, usuario_id: UUID, existente_id: int
) -> RascunhoDeNota:
    existente = consultar(conexao, existente_id, usuario_id)
    return existente.model_copy(
        update={"repetida": True, "nota_repetida_id": existente_id}
    )


def registrar_leitura(
    conexao: psycopg.Connection,
    usuario_id: UUID,
    conteudo: bytes,
    nota: NotaLida,
) -> RascunhoDeNota:
    _exigir_itens_gravaveis(nota)
    hash_imagem = calcular_hash(conteudo)
    impressao = calcular_impressao(nota)
    chave = nota.chave_acesso
    leitura_completa = all(
        item.descricao and item.quantidade is not None for item in nota.itens
    )

    existente = _buscar_repetida(
        conexao,
        usuario_id,
        chave,
        hash_imagem,
        nota.data if leitura_completa else None,
        impressao,
    )
    if existente:
        return _marcar_repetida(conexao, usuario_id, existente)
    try:
        with conexao.transaction():
            nota_id = conexao.execute(
                """
                INSERT INTO notas
                    (usuario_id, data, chave_acesso, hash_imagem, impressao_itens, json_ocr)
                VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
                """,
                (
                    usuario_id,
                    nota.data,
                    chave,
                    hash_imagem,
                    impressao,
                    Jsonb(nota.model_dump(mode="json")),
                ),
            ).fetchone()[0]
            with conexao.cursor() as cursor:
                cursor.executemany(
                    """
                    INSERT INTO itens_nota
                        (nota_id, ordem, descricao, quantidade, unidade, alimento)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    [
                        (
                            nota_id,
                            ordem,
                            item.descricao.strip() if item.descricao else None,
                            item.quantidade,
                            item.unidade,
                            porteiro.classificar(item.descricao),
                        )
                        for ordem, item in enumerate(nota.itens, start=1)
                    ],
                )
    except UniqueViolation:
        existente = _buscar_repetida(
            conexao,
            usuario_id,
            chave,
            hash_imagem,
            nota.data if leitura_completa else None,
            impressao,
        )
        if existente is None:
            raise
        return _marcar_repetida(conexao, usuario_id, existente)
    return consultar(conexao, nota_id, usuario_id)


def consultar(
    conexao: psycopg.Connection, nota_id: int, usuario_id: UUID
) -> RascunhoDeNota:
    with conexao.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            """
            SELECT id, status, data, chave_acesso FROM notas
            WHERE id = %s AND usuario_id = %s
            """,
            (nota_id, usuario_id),
        )
        nota = cursor.fetchone()
        if nota is None:
            raise _nota_nao_encontrada(nota_id)
        cursor.execute(
            """
            SELECT id, ordem, descricao, quantidade, unidade, alimento, origem
            FROM itens_nota WHERE nota_id = %s ORDER BY ordem
            """,
            (nota_id,),
        )
        itens = [ItemLido.model_validate(linha) for linha in cursor.fetchall()]
    return RascunhoDeNota(
        nota_id=nota["id"],
        status=nota["status"],
        data=nota["data"],
        chave_acesso=nota["chave_acesso"],
        repetida=False,
        itens=itens,
    )


def _texto(valor) -> str | None:
    if valor is None:
        return None
    if isinstance(valor, Decimal | float):
        return f"{float(valor):g}"
    return str(valor)


def _exigir_confirmacao_coerente(
    confirmacao: ConfirmacaoDeNota, ids_lidos: set[int]
) -> None:
    ids_enviados = [i.item_id for i in confirmacao.itens if i.item_id is not None]
    if len(ids_enviados) != len(set(ids_enviados)):
        raise ErroDeApi(422, "dados_invalidos", "Há item repetido na lista final.")
    desconhecidos = set(ids_enviados) - ids_lidos
    if desconhecidos:
        raise ErroDeApi(
            422,
            "dados_invalidos",
            f"Itens que não pertencem a esta nota: {sorted(desconhecidos)}.",
        )
    if any(not item.descricao.strip() for item in confirmacao.itens):
        raise ErroDeApi(422, "dados_invalidos", "Há item sem descrição.")


def confirmar(
    conexao: psycopg.Connection,
    nota_id: int,
    usuario_id: UUID,
    confirmacao: ConfirmacaoDeNota,
) -> NotaConfirmada:
    with conexao.transaction():
        with conexao.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT status, data, chave_acesso FROM notas
                WHERE id = %s AND usuario_id = %s FOR UPDATE
                """,
                (nota_id, usuario_id),
            )
            nota = cursor.fetchone()
            if nota is None:
                raise _nota_nao_encontrada(nota_id)
            if nota["status"] != StatusDaNota.RASCUNHO:
                raise ErroDeApi(
                    409, "estado_invalido", f"A nota já está {nota['status']}."
                )
            cursor.execute(
                """
                SELECT id, ordem, descricao, quantidade, unidade, alimento
                FROM itens_nota WHERE nota_id = %s ORDER BY ordem
                """,
                (nota_id,),
            )
            lidos = {linha["id"]: linha for linha in cursor.fetchall()}
        _exigir_confirmacao_coerente(confirmacao, set(lidos))

        correcoes: list[tuple] = []
        finais: list[tuple[int, NovoItemDespensa]] = []
        proxima_ordem = max((l["ordem"] for l in lidos.values()), default=0) + 1
        for item in confirmacao.itens:
            descricao = item.descricao.strip()
            if item.item_id is None:
                item_nota_id = conexao.execute(
                    """
                    INSERT INTO itens_nota (nota_id, ordem, origem, descricao, quantidade, unidade)
                    VALUES (%s, %s, 'usuario', %s, %s, %s) RETURNING id
                    """,
                    (nota_id, proxima_ordem, descricao, item.quantidade, item.unidade),
                ).fetchone()[0]
                proxima_ordem += 1
                correcoes.append((nota_id, item_nota_id, "adicionado", None, descricao))
            else:
                item_nota_id = item.item_id
                lido = lidos[item_nota_id]
                for campo, antes, depois in (
                    ("descricao", (lido["descricao"] or "").strip(), descricao),
                    ("quantidade", lido["quantidade"], Decimal(str(item.quantidade))),
                    ("unidade", lido["unidade"], item.unidade.value),
                ):
                    if antes != depois:
                        correcoes.append(
                            (
                                nota_id,
                                item_nota_id,
                                campo,
                                _texto(antes),
                                _texto(depois),
                            )
                        )
            finais.append(
                (
                    item_nota_id,
                    NovoItemDespensa(
                        nome=descricao,
                        quantidade=item.quantidade,
                        unidade=item.unidade,
                    ),
                )
            )
        enviados = {i.item_id for i in confirmacao.itens if i.item_id is not None}
        for item_id, lido in lidos.items():
            if item_id not in enviados and lido["alimento"] is not False:
                correcoes.append(
                    (nota_id, item_id, "removido", lido["descricao"], None)
                )

        novos = {}
        if confirmacao.data and confirmacao.data != nota["data"]:
            novos["data"] = confirmacao.data
            correcoes.append(
                (nota_id, None, "data", _texto(nota["data"]), str(confirmacao.data))
            )
        if (
            confirmacao.chave_acesso
            and confirmacao.chave_acesso != nota["chave_acesso"]
        ):
            novos["chave_acesso"] = confirmacao.chave_acesso
            correcoes.append(
                (
                    nota_id,
                    None,
                    "chave_acesso",
                    nota["chave_acesso"],
                    confirmacao.chave_acesso,
                )
            )
        atribuicoes = "".join(f", {campo} = %s" for campo in novos)
        try:
            with conexao.transaction():
                conexao.execute(
                    f"""
                    UPDATE notas SET status = 'confirmada',
                        confirmado_em = now(){atribuicoes}
                    WHERE id = %s AND usuario_id = %s
                    """,
                    (*novos.values(), nota_id, usuario_id),
                )
        except UniqueViolation as erro:
            raise ErroDeApi(
                409,
                "nota_repetida",
                "A chave de acesso informada já pertence a outra nota.",
            ) from erro

        with conexao.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO correcoes (nota_id, item_nota_id, campo, valor_ocr, valor_usuario)
                VALUES (%s, %s, %s, %s, %s)
                """,
                correcoes,
            )
        na_despensa = [
            despensa.adicionar(
                conexao,
                novo,
                usuario_id,
                origem="nota",
                item_nota_id=item_nota_id,
            )
            for item_nota_id, novo in finais
        ]
    return NotaConfirmada(
        nota_id=nota_id,
        status=StatusDaNota.CONFIRMADA,
        itens_na_despensa=na_despensa,
        correcoes_registradas=len(correcoes),
    )


def descartar(
    conexao: psycopg.Connection, nota_id: int, usuario_id: UUID
) -> NotaDescartada:
    linha = conexao.execute(
        """
        UPDATE notas SET status = 'descartada'
        WHERE id = %s AND usuario_id = %s AND status = 'rascunho' RETURNING id
        """,
        (nota_id, usuario_id),
    ).fetchone()
    if linha is None:
        existente = conexao.execute(
            "SELECT status FROM notas WHERE id = %s AND usuario_id = %s",
            (nota_id, usuario_id),
        ).fetchone()
        if existente is None:
            raise _nota_nao_encontrada(nota_id)
        raise ErroDeApi(409, "estado_invalido", f"A nota já está {existente[0]}.")
    return NotaDescartada(nota_id=nota_id, status=StatusDaNota.DESCARTADA)
