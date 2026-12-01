from langchain_openai import ChatOpenAI

from agentes.config import Configuracao

TEMPERATURA_PADRAO = 0.2
TIMEOUT_EM_SEGUNDOS = 60
TENTATIVAS = 2


def criar_modelo(config: Configuracao) -> ChatOpenAI:
    return ChatOpenAI(
        model=config.llm_model,
        base_url=config.llm_base_url,
        api_key=config.llm_api_key,
        temperature=TEMPERATURA_PADRAO,
        timeout=TIMEOUT_EM_SEGUNDOS,
        max_retries=TENTATIVAS,
    )
