import psycopg

from receitas.nutricao import FAIXA_DE_KCAL_POR_PORCAO

MAXIMO_SEM_CLASSIFICACAO = 0.01
MINIMO_COM_KCAL_POR_PORCAO = 0.90

CONTAGENS = """
    SELECT count(*),
           count(*) FILTER (WHERE nutricao_total IS NULL),
           count(*) FILTER (WHERE culinaria IS NULL OR categoria IS NULL
                              OR tempo_min IS NULL OR porcoes IS NULL),
           count(*) FILTER (WHERE embedding IS NULL),
           count(*) FILTER (WHERE kcal IS NOT NULL),
           count(*) FILTER (WHERE kcal NOT BETWEEN %s AND %s),
           count(*) FILTER (WHERE enriquecido_em IS NULL)
    FROM receitas
"""


class QualidadeInsuficiente(RuntimeError):
    pass


def contar(conexao: psycopg.Connection) -> dict[str, int]:
    nomes = (
        "receitas",
        "sem_nutricao",
        "sem_classificacao",
        "sem_embedding",
        "com_kcal_por_porcao",
        "kcal_fora_da_faixa",
        "pendentes",
    )
    linha = conexao.execute(CONTAGENS, FAIXA_DE_KCAL_POR_PORCAO).fetchone()
    return dict(zip(nomes, linha, strict=True))


def problemas(contagens: dict[str, int]) -> list[str]:
    total = contagens["receitas"]
    if not total:
        return ["nenhuma receita no banco"]
    encontrados = [
        f"{contagens[campo]} receitas {descricao}"
        for campo, descricao in (
            ("sem_nutricao", "sem nutrição total"),
            ("sem_embedding", "sem embedding"),
            ("kcal_fora_da_faixa", "com kcal por porção fora da faixa"),
        )
        if contagens[campo]
    ]
    if contagens["sem_classificacao"] / total > MAXIMO_SEM_CLASSIFICACAO:
        encontrados.append(
            f"{contagens['sem_classificacao']} receitas sem classificação completa"
        )
    if contagens["com_kcal_por_porcao"] / total < MINIMO_COM_KCAL_POR_PORCAO:
        encontrados.append(
            f"só {contagens['com_kcal_por_porcao']} de {total} receitas"
            " com kcal por porção"
        )
    return encontrados


def verificar(conexao: psycopg.Connection) -> dict[str, int]:
    contagens = contar(conexao)
    encontrados = problemas(contagens)
    if encontrados:
        raise QualidadeInsuficiente("; ".join(encontrados))
    return contagens


def marcar_enriquecidas(conexao: psycopg.Connection) -> int:
    with conexao.transaction():
        return conexao.execute(
            "UPDATE receitas SET enriquecido_em = now()"
            " WHERE enriquecido_em IS NULL"
            " AND nutricao_total IS NOT NULL AND embedding IS NOT NULL"
        ).rowcount
