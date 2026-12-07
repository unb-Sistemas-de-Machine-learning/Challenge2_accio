"""Chat no terminal com o supervisor: `python -m agentes.conversa --ajuda`."""

import argparse
import json
import os
import uuid
from pathlib import Path

import psycopg
from app.migracoes import aplicar_migracoes
from langchain_core.callbacks import BaseCallbackHandler

from agentes.banco import abrir_conexao
from agentes.codificador import codificar, reordenar
from agentes.config import carregar_configuracao
from agentes.inventario import criar_agente_de_inventario
from agentes.llm import criar_modelo
from agentes.rastreio import criar_cliente_langfuse, criar_rastreador
from agentes.receitas import criar_agente_de_receitas
from agentes.supervisor import conversar, criar_supervisor
from agentes.usuario import CONTA_INICIAL

CONVERSAS = Path(__file__).resolve().parents[1] / "avaliacao" / "conversas.json"
TAMANHO_DA_PREVIA = 140


class Acompanhante(BaseCallbackHandler):
    """Mostra cada tool que o agente chama e o que ela devolveu."""

    def __init__(self, escrever=print):
        self.escrever = escrever

    def on_tool_start(self, serialized, input_str, **kwargs):
        nome = (serialized or {}).get("name") or kwargs.get("name")
        self.escrever(f"   · tool {nome}({input_str})")

    def on_tool_end(self, output, **kwargs):
        previa = str(getattr(output, "content", output))[:TAMANHO_DA_PREVIA]
        self.escrever(f"     → {previa}")


def preparar_esquema(url: str, esquema: str, com_exemplo: bool) -> str:
    """Cria um esquema isolado (apagando o anterior) e devolve a URL que o usa."""
    with psycopg.connect(url, autocommit=True) as conexao:
        conexao.execute(f"DROP SCHEMA IF EXISTS {esquema} CASCADE")
        conexao.execute(f"CREATE SCHEMA {esquema}")
        conexao.execute(f"SET search_path TO {esquema}, public")
        aplicar_migracoes(conexao)
        if com_exemplo:
            itens = json.loads(CONVERSAS.read_text(encoding="utf-8"))["despensa_base"]
            for item in itens:
                conexao.execute(
                    "INSERT INTO itens_despensa "
                    "(nome, quantidade, unidade, origem, usuario_id) "
                    "VALUES (%(nome)s, %(quantidade)s, %(unidade)s, 'manual', %(usuario)s)",
                    {**item, "usuario": CONTA_INICIAL},
                )
    separador = "&" if "?" in url else "?"
    return f"{url}{separador}options=-c%20search_path%3D{esquema}%2Cpublic"


def argumentos():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--esquema", help="esquema isolado do banco (recriado a cada execução)"
    )
    parser.add_argument(
        "--despensa-de-exemplo",
        action="store_true",
        help="com --esquema: carrega a despensa de exemplo das conversas de teste",
    )
    parser.add_argument("--ambiente", choices=["teste", "demo"], default="teste")
    parser.add_argument("--perfil", choices=["pratico", "nutricao"], default="pratico")
    parser.add_argument("--conversa-id", default=None)
    parser.add_argument("--sem-rastreio", action="store_true")
    parser.add_argument("--silencioso", action="store_true", help="não mostra as tools")
    parser.add_argument(
        "--usuario-id",
        default=str(CONTA_INICIAL),
        help="dono da despensa (padrão: a conta inicial criada pela migração 003)",
    )
    return parser.parse_args()


def main() -> None:
    args = argumentos()
    if args.despensa_de_exemplo and not args.esquema:
        raise SystemExit(
            "--despensa-de-exemplo exige --esquema (não mexe na sua despensa real)"
        )
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("Defina DATABASE_URL (banco com a despensa e as receitas)")
    if args.esquema:
        os.environ["DATABASE_URL"] = preparar_esquema(
            url, args.esquema, args.despensa_de_exemplo
        )

    config = carregar_configuracao()
    llm = criar_modelo(config)
    grafo = criar_supervisor(
        llm,
        criar_agente_de_inventario(llm, abrir_conexao),
        criar_agente_de_receitas(llm, abrir_conexao, codificar, reordenar),
    )
    langfuse = None if args.sem_rastreio else criar_cliente_langfuse(config)
    conversa_id = args.conversa_id or f"terminal-{uuid.uuid4().hex[:6]}"
    print(f"Conversa {conversa_id} ({args.ambiente}). Digite /sair para terminar.\n")

    try:
        while True:
            try:
                texto = input("você> ").strip()
            except EOFError:
                break
            if texto == "/sair":
                break
            if not texto:
                continue
            rastreador = criar_rastreador(config) if langfuse else None
            acompanhante = None if args.silencioso else Acompanhante()
            saida = conversar(
                grafo,
                texto,
                conversa_id,
                rastreador=rastreador,
                ambiente=args.ambiente,
                callbacks=(acompanhante,) if acompanhante else (),
                usuario_id=args.usuario_id,
                perfil=args.perfil,
            )
            print(f"\nagente> {saida['resposta']}")
            detalhe = f"rota: {saida['rota'] or 'resposta direta'}"
            if saida["receitas_citadas"]:
                detalhe += f" | receitas citadas: {saida['receitas_citadas']}"
            if saida["erro"]:
                detalhe += f" | ERRO: {saida['erro']} (veja o log)"
            if rastreador and rastreador.last_trace_id:
                langfuse.flush()
                detalhe += f" | traço: {langfuse.get_trace_url(trace_id=rastreador.last_trace_id)}"
            print(f"   [{detalhe}]\n")
    finally:
        if langfuse:
            langfuse.flush()


if __name__ == "__main__":
    main()
