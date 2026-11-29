"""Ponto de entrada da API do Gestor de Despensa."""

from fastapi import FastAPI

# O FastAPI gera sozinho a documentação OpenAPI em /docs.
# O contrato oficial (S1-04) será definido antes de implementar as rotas de negócio.
app = FastAPI(title="Gestor de Despensa API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """Responde se o serviço está de pé.

    Healthcheck do Docker, teste de fumaça do deploy e a CI usam esta rota.
    Nesta etapa ela só confirma a API; a checagem do banco entra na etapa 4.
    """
    return {"status": "ok"}
