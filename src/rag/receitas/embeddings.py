import hashlib
import os
from collections.abc import Callable, Sequence

import psycopg

from receitas.esquema import aplicar_esquema

MODELO = "sentence-transformers/all-MiniLM-L6-v2"
REVISAO = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
DIMENSAO = 384
TAMANHO_DO_LOTE = 64

Codificador = Callable[[list[str]], Sequence[Sequence[float]]]


def texto_para_embedding(titulo: str, ner: str) -> str:
    return f"{titulo}. {ner}"


def assinar(texto: str) -> str:
    return hashlib.sha256(f"{MODELO}@{REVISAO}\x1f{texto}".encode()).hexdigest()


def para_vetor_sql(vetor: Sequence[float]) -> str:
    if len(vetor) != DIMENSAO:
        raise ValueError(f"Vetor com {len(vetor)} dimensões; esperadas {DIMENSAO}")
    return "[" + ",".join(str(float(valor)) for valor in vetor) + "]"


def carregar_codificador() -> Codificador:
    from sentence_transformers import SentenceTransformer

    modelo = SentenceTransformer(MODELO, revision=REVISAO, device="cpu")

    def codificar(textos: list[str]) -> Sequence[Sequence[float]]:
        return modelo.encode(textos, normalize_embeddings=True)

    return codificar


def buscar_pendentes(conexao: psycopg.Connection) -> list[tuple[int, str, str]]:
    linhas = conexao.execute(
        "SELECT id, titulo, ner_texto, embedding_assinatura, embedding IS NULL "
        "FROM receitas ORDER BY id"
    ).fetchall()
    pendentes = []
    for id_, titulo, ner, assinatura_gravada, sem_vetor in linhas:
        texto = texto_para_embedding(titulo, ner)
        assinatura = assinar(texto)
        if sem_vetor or assinatura_gravada != assinatura:
            pendentes.append((id_, texto, assinatura))
    return pendentes


def gerar_embeddings(
    conexao: psycopg.Connection,
    codificar: Codificador,
    tamanho_do_lote: int = TAMANHO_DO_LOTE,
) -> int:
    pendentes = buscar_pendentes(conexao)
    for inicio in range(0, len(pendentes), tamanho_do_lote):
        lote = pendentes[inicio : inicio + tamanho_do_lote]
        vetores = codificar([texto for _, texto, _ in lote])
        parametros = [
            (para_vetor_sql(vetor), assinatura, id_)
            for (id_, _, assinatura), vetor in zip(lote, vetores, strict=True)
        ]
        with conexao.transaction(), conexao.cursor() as cursor:
            cursor.executemany(
                "UPDATE receitas SET embedding = %s::vector, "
                "embedding_assinatura = %s WHERE id = %s",
                parametros,
            )
    return len(pendentes)


if __name__ == "__main__":
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as conexao:
        aplicar_esquema(conexao)
        print(f"Vetores gerados: {gerar_embeddings(conexao, carregar_codificador())}")
