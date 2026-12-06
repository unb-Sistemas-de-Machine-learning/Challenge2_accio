from types import SimpleNamespace

import pytest

from receitas.llm import ClienteLLM, RespostaInvalida


class CompletionsFalso:
    def __init__(self, conteudos):
        self.conteudos = list(conteudos)
        self.pedidos = []

    def create(self, **pedido):
        self.pedidos.append(pedido)
        mensagem = SimpleNamespace(content=self.conteudos.pop(0))
        return SimpleNamespace(choices=[SimpleNamespace(message=mensagem)])


def cliente_falso(*conteudos):
    completions = CompletionsFalso(conteudos)
    openai = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    return ClienteLLM(openai, "modelo"), completions


def test_pede_json_com_temperatura_zero():
    cliente, completions = cliente_falso('{"ok": 1}')

    assert cliente.pedir_json("sistema", "usuario") == {"ok": 1}
    assert completions.pedidos[0]["temperature"] == 0


def test_repete_quando_a_resposta_nao_e_json():
    cliente, completions = cliente_falso("lixo", '{"ok": 2}')

    assert cliente.pedir_json("s", "u") == {"ok": 2}
    assert len(completions.pedidos) == 2


def test_desiste_depois_das_tentativas():
    cliente, _ = cliente_falso("a", "b", "c")

    with pytest.raises(RespostaInvalida):
        cliente.pedir_json("s", "u")
