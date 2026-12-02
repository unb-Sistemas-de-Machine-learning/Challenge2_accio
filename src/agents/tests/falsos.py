from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field


class ModeloFalso(BaseChatModel):
    """Responde na ordem as mensagens combinadas e guarda o que recebeu."""

    respostas: list[AIMessage]
    recebido: list = Field(default_factory=list)
    ferramentas: list = Field(default_factory=list)
    posicao: int = 0

    @property
    def _llm_type(self) -> str:
        return "falso"

    def bind_tools(self, tools, **kwargs):
        self.ferramentas = [getattr(tool, "name", tool) for tool in tools]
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


TERMOS_DO_VETOR = ("chicken", "rice", "egg", "tomato", "lentil")
RECEITAS_DE_TESTE = {
    "chicken fried rice": "chicken, rice, eggs",
    "chicken noodle soup": "chicken broth, egg noodles",
    "grilled chicken salad": "chicken breast, lettuce",
    "tomato soup": "tomatoes, onion, water, salt",
    "tomato pasta": "tomato sauce, pasta",
    "lentil soup": "lentils, onion, water, salt",
    "rice pudding": "rice, milk, sugar",
    "pancakes": "flour, milk, eggs",
    "banana smoothie": "banana, milk",
    "garlic bread": "bread, garlic",
}


def codificar_falso(textos):
    from receitas.embeddings import DIMENSAO

    vetores = []
    for texto in textos:
        vetor = [float(termo in texto.lower()) for termo in TERMOS_DO_VETOR]
        vetores.append(vetor + [0.1] + [0.0] * (DIMENSAO - len(vetor) - 1))
    return vetores
