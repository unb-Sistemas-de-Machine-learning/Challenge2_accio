import json
from pathlib import Path

from app.main import app

ARQUIVO_DO_CONTRATO = Path(__file__).resolve().parents[1] / "openapi.json"


def gerar_contrato() -> str:
    return (
        json.dumps(app.openapi(), indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    ARQUIVO_DO_CONTRATO.write_text(gerar_contrato(), encoding="utf-8")
    print(f"Contrato gravado em {ARQUIVO_DO_CONTRATO}")
