from fastapi import FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware

from app.database import banco_disponivel

app = FastAPI(title="Gestor de Despensa API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8081"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health(response: Response) -> dict[str, str]:
    if not banco_disponivel():
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "erro", "banco": "indisponivel"}
    return {"status": "ok", "banco": "ok"}
