import psycopg


def resumo_das_receitas(conexao: psycopg.Connection) -> dict[str, int]:
    total = conexao.execute("SELECT count(*) FROM receitas").fetchone()[0]
    if total == 0:
        raise ValueError("A tabela receitas está vazia: rode a carga antes")
    return {"receitas": total}
