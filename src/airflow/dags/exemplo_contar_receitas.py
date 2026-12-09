from airflow.sdk import dag, task

from tarefas.banco import conectar
from tarefas.exemplo import resumo_das_receitas


@dag(schedule=None, catchup=False, tags=["exemplo"])
def exemplo_contar_receitas():
    @task
    def contar_receitas() -> dict[str, int]:
        with conectar("despensa_db") as conexao:
            resumo = resumo_das_receitas(conexao)
        print(resumo)
        return resumo

    contar_receitas()


exemplo_contar_receitas()
