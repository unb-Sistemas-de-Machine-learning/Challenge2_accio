import os
from pathlib import Path

import pendulum
import psycopg
from airflow.sdk import BaseHook, Variable, dag, get_current_context, task
from airflow.sdk.exceptions import AirflowFailException

from tarefas import qualidade_ocr

PASTA_DOS_RELATORIOS = Path(
    os.environ.get("QUALIDADE_OCR_RELATORIOS", "/opt/airflow/relatorios/qualidade_ocr")
)


def _conectar() -> psycopg.Connection:
    banco = BaseHook.get_connection("despensa_db")
    return psycopg.connect(
        host=banco.host,
        port=banco.port,
        dbname=banco.schema,
        user=banco.login,
        password=banco.password,
        connect_timeout=10,
    )


@dag(
    dag_id="qualidade_ocr",
    schedule="@daily",
    start_date=pendulum.datetime(2026, 12, 1, tz="UTC"),
    catchup=False,
    max_active_runs=1,
    tags=["ocr", "qualidade", "mlops"],
    doc_md=(
        "Mede quanto os usuários corrigem o OCR na tela de validação, confere a qualidade "
        "das notas gravadas e grava um relatório por dia. Falha em `verificar_limite` quando "
        "a taxa de itens corrigidos passa do limite, indicando avaliar o retreino. "
        "Detalhes em `docs/airflow-qualidade-ocr.md`."
    ),
)
def qualidade_ocr_dag():
    @task
    def coletar() -> dict:
        inicio, fim = qualidade_ocr.janela_do_dia_anterior(
            get_current_context()["dag_run"].run_after
        )
        with _conectar() as conexao:
            return qualidade_ocr.coletar(conexao, inicio, fim)

    @task
    def calcular_metricas(dados: dict) -> dict:
        return qualidade_ocr.calcular_metricas(dados)

    @task
    def verificar_qualidade(dados: dict) -> dict:
        return qualidade_ocr.verificar_qualidade(dados)

    @task
    def gravar_relatorio(dados: dict, metricas: dict, qualidade: dict) -> dict:
        relatorio = qualidade_ocr.montar_relatorio(
            dados,
            metricas,
            qualidade,
            limite=float(Variable.get("qualidade_ocr_limite", default=0.30)),
            minimo_notas=int(Variable.get("qualidade_ocr_minimo_notas", default=5)),
        )
        for caminho in qualidade_ocr.gravar_relatorio(relatorio, PASTA_DOS_RELATORIOS):
            print(f"Relatório gravado em {caminho}")
        return relatorio

    @task(retries=0)
    def verificar_limite(relatorio: dict) -> str:
        try:
            return qualidade_ocr.verificar_limite(relatorio)
        except qualidade_ocr.RetreinoSugerido as alerta:
            raise AirflowFailException(str(alerta)) from alerta

    dados = coletar()
    relatorio = gravar_relatorio(
        dados, calcular_metricas(dados), verificar_qualidade(dados)
    )
    verificar_limite(relatorio)


qualidade_ocr_dag()
