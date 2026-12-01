import sys

from airflow.dag_processing.dagbag import DagBag

PASTA_DE_DAGS = "/opt/airflow/dags"

dags = DagBag(PASTA_DE_DAGS)
for arquivo, erro in dags.import_errors.items():
    print(f"ERRO em {arquivo}:\n{erro}")
if dags.import_errors or not dags.dags:
    sys.exit(f"Falhou: {len(dags.import_errors)} com erro, {len(dags.dags)} importadas")
print("DAGs importadas:", ", ".join(sorted(dags.dags)))
