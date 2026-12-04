from dataclasses import dataclass

from agentes.config import carregar_configuracao
from agentes.llm import criar_modelo
from agentes.rastreio import criar_cliente_langfuse, criar_rastreador

PERGUNTA = "Responda em uma frase curta: qual é a capital do Brasil?"
TAGS_DO_TESTE = ["teste", "s1-03"]


class ErroDeConexao(Exception):
    pass


@dataclass(frozen=True)
class ResultadoDoTeste:
    resposta: str
    modelo: str
    tokens_de_entrada: int | None
    tokens_de_saida: int | None
    url_do_traco: str | None


def executar_teste(
    modelo, langfuse, rastreador, nome_do_modelo: str
) -> ResultadoDoTeste:
    if not langfuse.auth_check():
        raise ErroDeConexao(
            "LangFuse recusou as chaves: confira LANGFUSE_PUBLIC_KEY, "
            "LANGFUSE_SECRET_KEY e LANGFUSE_BASE_URL (região do projeto)"
        )
    resposta = modelo.invoke(
        PERGUNTA,
        config={
            "callbacks": [rastreador],
            "metadata": {"langfuse_tags": TAGS_DO_TESTE},
        },
    )
    langfuse.flush()
    uso = getattr(resposta, "usage_metadata", None) or {}
    return ResultadoDoTeste(
        resposta=str(resposta.content),
        modelo=nome_do_modelo,
        tokens_de_entrada=uso.get("input_tokens"),
        tokens_de_saida=uso.get("output_tokens"),
        url_do_traco=langfuse.get_trace_url(trace_id=rastreador.last_trace_id),
    )


def main() -> None:
    config = carregar_configuracao()
    try:
        resultado = executar_teste(
            criar_modelo(config),
            criar_cliente_langfuse(config),
            criar_rastreador(config),
            config.llm_model,
        )
    except ErroDeConexao as erro:
        raise SystemExit(f"ERRO: {erro}") from erro
    print(f"Modelo: {resultado.modelo}")
    print(f"Resposta: {resultado.resposta}")
    print(
        f"Tokens: {resultado.tokens_de_entrada} de entrada, "
        f"{resultado.tokens_de_saida} de saída"
    )
    print(f"Traço: {resultado.url_do_traco or 'veja a aba Tracing no painel'}")


if __name__ == "__main__":
    main()
