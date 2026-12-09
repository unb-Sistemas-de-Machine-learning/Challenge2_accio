from langfuse import Langfuse
from langfuse.langchain import CallbackHandler

from agentes.config import Configuracao


def criar_cliente_langfuse(config: Configuracao) -> Langfuse:
    return Langfuse(
        public_key=config.langfuse_public_key,
        secret_key=config.langfuse_secret_key.get_secret_value(),
        base_url=config.langfuse_base_url,
    )


def criar_rastreador(config: Configuracao) -> CallbackHandler:
    return CallbackHandler(public_key=config.langfuse_public_key)
