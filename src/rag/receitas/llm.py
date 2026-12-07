import json
import os

from openai import OpenAI

TENTATIVAS = 3
TEMPERATURA = 0


class RespostaInvalida(RuntimeError):
    pass


class ClienteLLM:
    def __init__(self, cliente: OpenAI, modelo: str):
        self.cliente = cliente
        self.modelo = modelo

    @classmethod
    def do_ambiente(cls) -> "ClienteLLM":
        if not os.getenv("LLM_API_KEY"):
            raise RuntimeError("defina LLM_API_KEY (veja o .env.example)")
        cliente = OpenAI(
            api_key=os.environ["LLM_API_KEY"],
            base_url=os.getenv("LLM_BASE_URL", "https://api.deepseek.com"),
            timeout=180,
            max_retries=3,
        )
        return cls(cliente, os.getenv("LLM_MODEL", "deepseek-chat"))

    def pedir_json(self, sistema: str, usuario: str, max_tokens: int = 8000) -> dict:
        for _ in range(TENTATIVAS):
            resposta = self.cliente.chat.completions.create(
                model=self.modelo,
                messages=[
                    {"role": "system", "content": sistema},
                    {"role": "user", "content": usuario},
                ],
                response_format={"type": "json_object"},
                max_tokens=max_tokens,
                temperature=TEMPERATURA,
            )
            conteudo = (resposta.choices[0].message.content or "").strip()
            try:
                return json.loads(conteudo)
            except json.JSONDecodeError:
                continue
        raise RespostaInvalida(f"o modelo não devolveu JSON em {TENTATIVAS} tentativas")
