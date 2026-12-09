from pathlib import Path

from pydantic import SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

ARQUIVO_ENV = Path(__file__).resolve().parents[3] / ".env"


class ErroDeConfiguracao(Exception):
    pass


class Configuracao(BaseSettings):
    model_config = SettingsConfigDict(env_file=ARQUIVO_ENV, extra="ignore")

    llm_api_key: SecretStr
    llm_base_url: str = "https://api.deepseek.com"
    llm_model: str = "deepseek-chat"
    langfuse_public_key: str
    langfuse_secret_key: SecretStr
    langfuse_base_url: str = "https://cloud.langfuse.com"


def carregar_configuracao() -> Configuracao:
    try:
        return Configuracao()
    except ValidationError as erro:
        faltando = sorted(
            {str(e["loc"][0]).upper() for e in erro.errors() if e["type"] == "missing"}
        )
        raise ErroDeConfiguracao(
            "Defina no .env (ou no ambiente): " + ", ".join(faltando)
        ) from erro
