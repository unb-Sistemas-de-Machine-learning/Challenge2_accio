import psycopg
from airflow.sdk import BaseHook


def conectar(id_da_conexao: str) -> psycopg.Connection:
    banco = BaseHook.get_connection(id_da_conexao)
    return psycopg.connect(
        host=banco.host,
        port=banco.port,
        dbname=banco.schema,
        user=banco.login,
        password=banco.password,
        connect_timeout=10,
    )
