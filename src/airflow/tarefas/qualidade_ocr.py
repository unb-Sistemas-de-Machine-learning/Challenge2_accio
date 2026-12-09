import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

DIAS_PARA_RASCUNHO_PARADO = 2
CAMPOS_DE_ITEM = ("descricao", "quantidade", "unidade", "removido")
CAMPOS_DE_NOTA = ("data", "chave_acesso")

NOTAS_CONFIRMADAS = """
    SELECT id, data, chave_acesso
    FROM notas
    WHERE status = 'confirmada' AND confirmado_em >= %(inicio)s AND confirmado_em < %(fim)s
    ORDER BY id
"""

ITENS_DAS_NOTAS = """
    SELECT i.id, i.nota_id, i.origem
    FROM itens_nota i
    JOIN notas n ON n.id = i.nota_id
    WHERE n.status = 'confirmada' AND n.confirmado_em >= %(inicio)s AND n.confirmado_em < %(fim)s
    ORDER BY i.nota_id, i.ordem
"""

CORRECOES_DAS_NOTAS = """
    SELECT c.nota_id, c.item_nota_id, c.campo
    FROM correcoes c
    JOIN notas n ON n.id = c.nota_id
    WHERE n.status = 'confirmada' AND n.confirmado_em >= %(inicio)s AND n.confirmado_em < %(fim)s
    ORDER BY c.id
"""

NOTAS_REPETIDAS = """
    SELECT data, array_agg(id ORDER BY id) AS ids
    FROM notas
    WHERE status <> 'descartada' AND criado_em < %(fim)s
    GROUP BY usuario_id, data, impressao_itens
    HAVING count(*) > 1
    ORDER BY data NULLS LAST
"""

RASCUNHOS_PARADOS = """
    SELECT id
    FROM notas
    WHERE status = 'rascunho' AND criado_em < %(limite_rascunho)s
    ORDER BY id
"""


def janela_do_dia_anterior(referencia: datetime) -> tuple[datetime, datetime]:
    fim = referencia.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    return fim - timedelta(days=1), fim


def _linhas(conexao: psycopg.Connection, sql: str, parametros: dict) -> list[dict]:
    with conexao.cursor(row_factory=dict_row) as cursor:
        cursor.execute(sql, parametros)
        return cursor.fetchall()


def _texto_da_data(valor: date | None) -> str | None:
    return valor.isoformat() if valor else None


def coletar(conexao: psycopg.Connection, inicio: datetime, fim: datetime) -> dict:
    parametros = {
        "inicio": inicio,
        "fim": fim,
        "limite_rascunho": fim - timedelta(days=DIAS_PARA_RASCUNHO_PARADO),
    }
    notas = _linhas(conexao, NOTAS_CONFIRMADAS, parametros)
    itens = _linhas(conexao, ITENS_DAS_NOTAS, parametros)
    correcoes = _linhas(conexao, CORRECOES_DAS_NOTAS, parametros)
    repetidas = _linhas(conexao, NOTAS_REPETIDAS, parametros)
    rascunhos = _linhas(conexao, RASCUNHOS_PARADOS, parametros)
    return {
        "inicio": inicio.isoformat(),
        "fim": fim.isoformat(),
        "notas": [{**nota, "data": _texto_da_data(nota["data"])} for nota in notas],
        "itens": itens,
        "correcoes": correcoes,
        "repetidas": [
            {"data": _texto_da_data(grupo["data"]), "ids": list(grupo["ids"])}
            for grupo in repetidas
        ],
        "rascunhos_parados": [linha["id"] for linha in rascunhos],
    }


def _taxa(parte: int, total: int) -> float | None:
    return round(parte / total, 4) if total else None


def calcular_metricas(dados: dict) -> dict:
    notas = dados["notas"]
    itens_ocr = {item["id"] for item in dados["itens"] if item["origem"] == "ocr"}
    itens_do_usuario = [item for item in dados["itens"] if item["origem"] == "usuario"]
    correcoes = dados["correcoes"]

    itens_por_campo = {
        campo: {
            c["item_nota_id"]
            for c in correcoes
            if c["campo"] == campo and c["item_nota_id"] in itens_ocr
        }
        for campo in CAMPOS_DE_ITEM
    }
    itens_corrigidos = set().union(*itens_por_campo.values())
    itens_finais = (
        len(itens_ocr) - len(itens_por_campo["removido"]) + len(itens_do_usuario)
    )
    notas_com_correcao = {c["nota_id"] for c in correcoes}
    notas_por_campo = {
        campo: {c["nota_id"] for c in correcoes if c["campo"] == campo}
        for campo in CAMPOS_DE_NOTA
    }

    return {
        "notas_confirmadas": len(notas),
        "itens_lidos_pelo_ocr": len(itens_ocr),
        "itens_corrigidos": len(itens_corrigidos),
        "taxa_itens_corrigidos": _taxa(len(itens_corrigidos), len(itens_ocr)),
        "itens_por_campo": {
            campo: {"itens": len(ids), "taxa": _taxa(len(ids), len(itens_ocr))}
            for campo, ids in itens_por_campo.items()
        },
        "itens_adicionados": {
            "itens": len(itens_do_usuario),
            "taxa": _taxa(len(itens_do_usuario), itens_finais),
        },
        "notas_100_corretas": {
            "notas": len(notas) - len(notas_com_correcao),
            "taxa": _taxa(len(notas) - len(notas_com_correcao), len(notas)),
        },
        "notas_por_campo": {
            campo: {"notas": len(ids), "taxa": _taxa(len(ids), len(notas))}
            for campo, ids in notas_por_campo.items()
        },
    }


def verificar_qualidade(dados: dict) -> dict:
    notas = dados["notas"]
    return {
        "notas_repetidas": dados["repetidas"],
        "notas_sem_data": [n["id"] for n in notas if n["data"] is None],
        "notas_sem_chave_acesso": [n["id"] for n in notas if n["chave_acesso"] is None],
        "rascunhos_parados": {
            "dias": DIAS_PARA_RASCUNHO_PARADO,
            "notas": dados["rascunhos_parados"],
        },
    }


DENTRO_DO_LIMITE = "dentro_do_limite"
ACIMA_DO_LIMITE = "acima_do_limite"
DADOS_INSUFICIENTES = "dados_insuficientes"

DESCRICAO_DA_SITUACAO = {
    DENTRO_DO_LIMITE: "Dentro do limite",
    ACIMA_DO_LIMITE: "Acima do limite: avaliar retreino do OCR",
    DADOS_INSUFICIENTES: "Dados insuficientes para avaliar",
}


def avaliar_situacao(metricas: dict, limite: float, minimo_notas: int) -> str:
    if metricas["notas_confirmadas"] < minimo_notas:
        return DADOS_INSUFICIENTES
    if metricas["taxa_itens_corrigidos"] > limite:
        return ACIMA_DO_LIMITE
    return DENTRO_DO_LIMITE


def montar_relatorio(
    dados: dict, metricas: dict, qualidade: dict, limite: float, minimo_notas: int
) -> dict:
    return {
        "dia": datetime.fromisoformat(dados["inicio"]).date().isoformat(),
        "janela": {"inicio": dados["inicio"], "fim": dados["fim"]},
        "limite": {"taxa_itens_corrigidos": limite, "minimo_notas": minimo_notas},
        "situacao": avaliar_situacao(metricas, limite, minimo_notas),
        "metricas": metricas,
        "qualidade": qualidade,
    }


def _percentual(taxa: float | None) -> str:
    return "-" if taxa is None else f"{taxa * 100:.1f}%".replace(".", ",")


def _ids(lista: list) -> str:
    return ", ".join(str(i) for i in lista) if lista else "nenhuma"


def _markdown(relatorio: dict) -> str:
    m = relatorio["metricas"]
    q = relatorio["qualidade"]
    limite = relatorio["limite"]
    linhas = [
        f"# Qualidade do OCR em {relatorio['dia']}",
        "",
        f"Janela: {relatorio['janela']['inicio']} a {relatorio['janela']['fim']}",
        "",
        (
            f"**Situação: {DESCRICAO_DA_SITUACAO[relatorio['situacao']]}** "
            f"(limite de {_percentual(limite['taxa_itens_corrigidos'])} de itens corrigidos, "
            f"com no mínimo {limite['minimo_notas']} notas confirmadas)"
        ),
        "",
        "## Métricas",
        "",
        "| Métrica | Valor |",
        "|---|---|",
        f"| Notas confirmadas | {m['notas_confirmadas']} |",
        f"| Itens lidos pelo OCR | {m['itens_lidos_pelo_ocr']} |",
        (
            f"| Itens corrigidos | {m['itens_corrigidos']} "
            f"({_percentual(m['taxa_itens_corrigidos'])}) |"
        ),
    ]
    for campo in CAMPOS_DE_ITEM:
        valor = m["itens_por_campo"][campo]
        linhas.append(
            f"| Itens com `{campo}` | {valor['itens']} ({_percentual(valor['taxa'])}) |"
        )
    adicionados = m["itens_adicionados"]
    corretas = m["notas_100_corretas"]
    linhas += [
        (
            f"| Itens adicionados pelo usuário | {adicionados['itens']} "
            f"({_percentual(adicionados['taxa'])} dos itens finais) |"
        ),
        f"| Notas 100% corretas | {corretas['notas']} ({_percentual(corretas['taxa'])}) |",
    ]
    for campo in CAMPOS_DE_NOTA:
        valor = m["notas_por_campo"][campo]
        linhas.append(
            f"| Notas com `{campo}` corrigida | {valor['notas']} ({_percentual(valor['taxa'])}) |"
        )
    repetidas = [
        f"{_ids(g['ids'])} ({g['data'] or 'sem data'})" for g in q["notas_repetidas"]
    ]
    linhas += [
        "",
        "## Qualidade dos dados",
        "",
        f"- Notas repetidas: {'; '.join(repetidas) or 'nenhuma'}",
        f"- Notas confirmadas sem data: {_ids(q['notas_sem_data'])}",
        f"- Notas confirmadas sem chave de acesso: {_ids(q['notas_sem_chave_acesso'])}",
        (
            f"- Rascunhos parados há mais de {q['rascunhos_parados']['dias']} dias: "
            f"{_ids(q['rascunhos_parados']['notas'])}"
        ),
        "",
    ]
    return "\n".join(linhas)


def gravar_relatorio(relatorio: dict, pasta: Path) -> list[Path]:
    pasta.mkdir(parents=True, exist_ok=True)
    base = pasta / f"relatorio_{relatorio['dia']}"
    json_path = base.with_suffix(".json")
    md_path = base.with_suffix(".md")
    json_path.write_text(
        json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    md_path.write_text(_markdown(relatorio), encoding="utf-8")
    return [json_path, md_path]


class RetreinoSugerido(Exception):
    pass


def verificar_limite(relatorio: dict) -> str:
    situacao = relatorio["situacao"]
    if situacao == ACIMA_DO_LIMITE:
        metricas = relatorio["metricas"]
        limite = relatorio["limite"]
        raise RetreinoSugerido(
            f"Em {relatorio['dia']}, {_percentual(metricas['taxa_itens_corrigidos'])} dos itens "
            f"lidos pelo OCR foram corrigidos ({metricas['itens_corrigidos']} de "
            f"{metricas['itens_lidos_pelo_ocr']}, em {metricas['notas_confirmadas']} notas), acima "
            f"do limite de {_percentual(limite['taxa_itens_corrigidos'])}. Avaliar retreino do "
            f"OCR; detalhes em relatorio_{relatorio['dia']}.md."
        )
    return situacao
