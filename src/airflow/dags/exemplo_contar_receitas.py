import psycopg
from airflow.sdk import BaseHook, dag, task

from tarefas.exemplo import resumo_das_receitas


@dag(schedule=None, catchup=False, tags=["exemplo"])
def exemplo_contar_receitas():
    @task
    def contar_receitas() -> dict[str, int]:
        banco = BaseHook.get_connection("despensa_db")
        with psycopg.connect(
            host=banco.host,
            port=banco.port,
            dbname=banco.schema,
            user=banco.login,
            password=banco.password,
            connect_timeout=10,
        ) as conexao:
            resumo = resumo_das_receitas(conexao)
        print(resumo)
        return resumo

    contar_receitas()


exemplo_contar_receitas()
