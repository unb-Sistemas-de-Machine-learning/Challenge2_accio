FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/src/api:/app/src/agents:/app/src/rag:/app/src/ocr \
    HF_HOME=/modelos/huggingface \
    OCR_PASTA_DOS_PESOS=/modelos/ocr

WORKDIR /app

COPY src/infra/requirements.txt src/infra/
COPY src/api/requirements.txt src/api/
COPY src/agents/requirements.txt src/agents/
COPY src/ocr/requirements.txt src/ocr/requirements-treino.txt src/ocr/
RUN pip install -r src/infra/requirements.txt

# O download pelo protocolo xet travou em teste; HTTP comum.
ENV HF_HUB_DISABLE_XET=1

COPY src/api/app src/api/app
COPY src/api/migrations src/api/migrations
COPY src/agents/agentes src/agents/agentes
COPY src/rag/receitas src/rag/receitas
COPY src/rag/sql src/rag/sql
COPY src/ocr/artefatos src/ocr/artefatos
COPY src/ocr/gerador src/ocr/gerador
COPY src/ocr/inferencia src/ocr/inferencia
COPY src/ocr/treino src/ocr/treino

# As pastas já nascem do appuser para os volumes montados nelas serem graváveis.
RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /modelos/huggingface /modelos/ocr \
    && chown -R appuser /modelos
USER appuser

EXPOSE 8000

# Folga grande na subida: na primeira vez os modelos são baixados.
HEALTHCHECK --interval=15s --timeout=5s --start-period=600s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
