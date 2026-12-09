from dataclasses import asdict
from datetime import timedelta
from pathlib import Path

from airflow.sdk import dag, task

from tarefas.ativos import RECEITAS

PASTA_DA_TACO = Path("/opt/airflow/data/raw/taco")
CONEXAO = "receitas_db"
REPETIR_CHAMADA_EXTERNA = {"retries": 2, "retry_delay": timedelta(minutes=1)}


@dag(schedule=[RECEITAS], catchup=False, tags=["receitas", "S2-12"])
def enriquecimento_receitas():
    @task
    def aplicar_esquema() -> list[str]:
        from receitas.esquema import aplicar_esquema as aplicar

        from tarefas.banco import conectar

        with conectar(CONEXAO) as conexao:
            return aplicar(conexao)

    @task(**REPETIR_CHAMADA_EXTERNA)
    def carregar_taco() -> int:
        from receitas.taco import baixar_taco
        from receitas.taco import carregar_taco as carregar

        from tarefas.banco import conectar

        with conectar(CONEXAO) as conexao:
            return carregar(conexao, baixar_taco(PASTA_DA_TACO))

    @task(**REPETIR_CHAMADA_EXTERNA)
    def estimar_acucar() -> int:
        from receitas.llm import ClienteLLM
        from receitas.nutricao_llm import estimar_acucar as estimar

        from tarefas.banco import conectar

        with conectar(CONEXAO) as conexao:
            return estimar(conexao, ClienteLLM.do_ambiente())

    @task(**REPETIR_CHAMADA_EXTERNA)
    def mapear_ingredientes() -> dict:
        from receitas.llm import ClienteLLM
        from receitas.nutricao_llm import mapear_ingredientes as mapear

        from tarefas.banco import conectar

        with conectar(CONEXAO) as conexao:
            return asdict(mapear(conexao, ClienteLLM.do_ambiente()))

    @task(**REPETIR_CHAMADA_EXTERNA)
    def classificar() -> dict:
        from receitas.classificacao import classificar_receitas
        from receitas.llm import ClienteLLM

        from tarefas.banco import conectar

        with conectar(CONEXAO) as conexao:
            return asdict(classificar_receitas(conexao, ClienteLLM.do_ambiente()))

    @task
    def calcular_nutricao() -> dict:
        from receitas.nutricao import calcular_nutricao as calcular

        from tarefas.banco import conectar

        with conectar(CONEXAO) as conexao:
            return calcular(conexao)

    @task
    def gerar_embeddings() -> int:
        from receitas.embeddings import buscar_pendentes, carregar_codificador
        from receitas.embeddings import gerar_embeddings as gerar

        from tarefas.banco import conectar

        with conectar(CONEXAO) as conexao:
            if not buscar_pendentes(conexao):
                return 0
            return gerar(conexao, carregar_codificador())

    @task
    def verificar() -> dict:
        from receitas.enriquecimento import verificar as verificar_qualidade

        from tarefas.banco import conectar

        with conectar(CONEXAO) as conexao:
            return verificar_qualidade(conexao)

    @task
    def marcar_enriquecidas() -> int:
        from receitas.enriquecimento import marcar_enriquecidas as marcar

        from tarefas.banco import conectar

        with conectar(CONEXAO) as conexao:
            return marcar(conexao)

    esquema = aplicar_esquema()
    taco = carregar_taco()
    classificacao = classificar()
    embeddings = gerar_embeddings()
    nutricao = calcular_nutricao()

    esquema >> [taco, classificacao, embeddings]
    taco >> [estimar_acucar(), mapear_ingredientes()] >> nutricao
    classificacao >> nutricao
    [nutricao, embeddings] >> verificar() >> marcar_enriquecidas()


enriquecimento_receitas()
