from types import SimpleNamespace

import pytest

from agentes.teste_llm import PERGUNTA, ErroDeConexao, executar_teste


class LangfuseFalso:
    def __init__(self, chaves_validas=True):
        self.chaves_validas = chaves_validas
        self.descarregado = False

    def auth_check(self):
        return self.chaves_validas

    def flush(self):
        self.descarregado = True

    def get_trace_url(self, trace_id=None):
        return f"https://langfuse.exemplo/traces/{trace_id}"


class ModeloFalso:
    def __init__(self):
        self.chamadas = []

    def invoke(self, pergunta, config):
        self.chamadas.append((pergunta, config))
        return SimpleNamespace(
            content="Brasília.",
            usage_metadata={"input_tokens": 20, "output_tokens": 3},
        )


RASTREADOR = SimpleNamespace(last_trace_id="abc123")


def test_chama_o_modelo_com_o_rastreador_e_as_tags_de_teste():
    modelo, langfuse = ModeloFalso(), LangfuseFalso()

    resultado = executar_teste(modelo, langfuse, RASTREADOR, "deepseek-chat")

    pergunta, config = modelo.chamadas[0]
    assert pergunta == PERGUNTA
    assert config["callbacks"] == [RASTREADOR]
    assert "teste" in config["metadata"]["langfuse_tags"]
    assert resultado.resposta == "Brasília."
    assert (resultado.tokens_de_entrada, resultado.tokens_de_saida) == (20, 3)
    assert resultado.url_do_traco == "https://langfuse.exemplo/traces/abc123"


def test_envia_os_dados_ao_langfuse_antes_de_terminar():
    langfuse = LangfuseFalso()

    executar_teste(ModeloFalso(), langfuse, RASTREADOR, "deepseek-chat")

    assert langfuse.descarregado


def test_chaves_do_langfuse_recusadas_param_antes_de_chamar_o_modelo():
    modelo = ModeloFalso()

    with pytest.raises(ErroDeConexao, match="LANGFUSE_PUBLIC_KEY"):
        executar_teste(modelo, LangfuseFalso(chaves_validas=False), RASTREADOR, "x")

    assert modelo.chamadas == []
