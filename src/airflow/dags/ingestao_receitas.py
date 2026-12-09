from datetime import timedelta
from pathlib import Path

from airflow.sdk import dag, task

from tarefas.ativos import RECEITAS

PASTA_DAS_RECEITAS = Path("/opt/airflow/data/raw/recipe_nlg_lite")
CONEXAO = "receitas_db"


@dag(schedule=None, catchup=False, tags=["receitas", "S2-09"])
def ingestao_receitas():
    @task(retries=2, retry_delay=timedelta(minutes=1))
    def baixar() -> str:
        from receitas.baixar import baixar_receitas

        return str(baixar_receitas(PASTA_DAS_RECEITAS))

    @task
    def validar(caminho: str) -> dict:
        from receitas.validacao import validar_arquivo

        return validar_arquivo(Path(caminho)).resumo()

    @task
    def aplicar_esquema() -> list[str]:
        from receitas.esquema import aplicar_esquema as aplicar

        from tarefas.banco import conectar

        with conectar(CONEXAO) as conexao:
            return aplicar(conexao)

    @task(outlets=[RECEITAS])
    def carregar(caminho: str) -> dict:
        from receitas.carga import carregar as carregar_receitas
        from receitas.carga import ler_csv

        from tarefas.banco import conectar

        with conectar(CONEXAO) as conexao:
            relatorio = carregar_receitas(conexao, ler_csv(Path(caminho)))
        print(relatorio)
        return relatorio.resumo()

    caminho = baixar()
    validar(caminho) >> aplicar_esquema() >> carregar(caminho)


ingestao_receitas()
