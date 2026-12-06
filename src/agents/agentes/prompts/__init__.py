import re
from datetime import date
from pathlib import Path

PASTA = Path(__file__).parent
VERSAO = re.compile(r"<!--\s*versao:\s*(\S+)\s*-->")


def carregar_prompt(nome: str) -> tuple[str, str]:
    texto = (PASTA / f"{nome}.md").read_text(encoding="utf-8")
    versao = VERSAO.match(texto)
    if versao is None:
        raise ValueError(f"o prompt {nome} não declara a versão na primeira linha")
    return texto[versao.end() :].strip(), versao.group(1)


def preencher(prompt: str, hoje: date | None = None) -> str:
    return prompt.replace("{hoje}", (hoje or date.today()).strftime("%d/%m/%Y"))
