from fastapi import FastAPI, Response, status

from app.database import banco_disponivel

app = FastAPI(title="Gestor de Despensa API", version="0.1.0")


@app.get("/health")
def health(response: Response) -> dict[str, str]:
    if not banco_disponivel():
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "erro", "banco": "indisponivel"}
    return {"status": "ok", "banco": "ok"}
