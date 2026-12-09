import pytest

from agentes.config import Configuracao, ErroDeConfiguracao, carregar_configuracao
from agentes.llm import criar_modelo

VARIAVEIS = {
    "LLM_API_KEY": "chave-secreta-de-teste",
    "LANGFUSE_PUBLIC_KEY": "pk-lf-teste",
    "LANGFUSE_SECRET_KEY": "sk-lf-teste",
}


@pytest.fixture(autouse=True)
def ambiente_limpo(monkeypatch, tmp_path):
    monkeypatch.setattr(
        Configuracao,
        "model_config",
        {**Configuracao.model_config, "env_file": tmp_path / ".env"},
    )
    for nome in [*VARIAVEIS, "LLM_BASE_URL", "LLM_MODEL", "LANGFUSE_BASE_URL"]:
        monkeypatch.delenv(nome, raising=False)


def _definir(monkeypatch, **extras):
    for nome, valor in {**VARIAVEIS, **extras}.items():
        monkeypatch.setenv(nome, valor)


def test_le_as_variaveis_com_padroes_do_deepseek(monkeypatch):
    _definir(monkeypatch)

    config = carregar_configuracao()

    assert config.llm_base_url == "https://api.deepseek.com"
    assert config.llm_model == "deepseek-chat"
    assert config.langfuse_base_url == "https://cloud.langfuse.com"


def test_variaveis_podem_trocar_o_provedor(monkeypatch):
    _definir(monkeypatch, LLM_BASE_URL="https://api.openai.com/v1", LLM_MODEL="gpt-x")

    config = carregar_configuracao()

    assert (config.llm_base_url, config.llm_model) == (
        "https://api.openai.com/v1",
        "gpt-x",
    )


def test_erro_lista_os_nomes_que_faltam_sem_mostrar_valores(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "chave-secreta-de-teste")

    with pytest.raises(ErroDeConfiguracao) as erro:
        carregar_configuracao()

    mensagem = str(erro.value)
    assert "LANGFUSE_PUBLIC_KEY" in mensagem
    assert "LANGFUSE_SECRET_KEY" in mensagem
    assert "chave-secreta-de-teste" not in mensagem


def test_chaves_nao_aparecem_na_representacao_da_configuracao(monkeypatch):
    _definir(monkeypatch)

    config = carregar_configuracao()

    assert "chave-secreta-de-teste" not in repr(config)
    assert "sk-lf-teste" not in repr(config)


def test_modelo_usa_endereco_e_nome_configurados(monkeypatch):
    _definir(monkeypatch)

    modelo = criar_modelo(carregar_configuracao())

    assert modelo.model_name == "deepseek-chat"
    assert str(modelo.openai_api_base) == "https://api.deepseek.com"
    assert "chave-secreta-de-teste" not in repr(modelo)
