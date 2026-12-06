FROM apache/airflow:3.4.0

COPY requirements.txt /requirements.txt
RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" -r /requirements.txt \
    --extra-index-url https://download.pytorch.org/whl/cpu

ENV HF_HOME=/opt/airflow/hf-cache
RUN mkdir -p "$HF_HOME" && chmod g+rwx "$HF_HOME"
