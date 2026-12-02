from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field


class ModeloFalso(BaseChatModel):
    """Responde na ordem as mensagens combinadas e guarda o que recebeu."""

    respostas: list[AIMessage]
    recebido: list = Field(default_factory=list)
    posicao: int = 0

    @property
    def _llm_type(self) -> str:
        return "falso"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self.recebido.append(list(messages))
        resposta = self.respostas[self.posicao]
        self.posicao += 1
        return ChatResult(generations=[ChatGeneration(message=resposta)])


def chamada(ferramenta: str, /, **argumentos) -> AIMessage:
    return AIMessage(
        content="",
        tool_calls=[
            {
                "name": ferramenta,
                "args": argumentos,
                "id": f"id-{ferramenta}",
                "type": "tool_call",
            }
        ],
    )
