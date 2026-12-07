"""Roda as conversas de teste com o LLM real: `python -m agentes.avaliar`."""

import argparse
import io
import json
import os
import random
import time
import unicodedata
from collections import defaultdict
from dataclasses import replace
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from statistics import mean

from app.modelos import ConfirmacaoDeNota
from app.servicos import despensa, ingestao
from app.servicos import ocr as servico_de_ocr
from langchain_core.callbacks import BaseCallbackHandler
from langfuse import get_client

from agentes.banco import abrir_conexao
from agentes.codificador import codificar, reordenar
from agentes.conversa import preparar_esquema
from agentes.servico_de_chat import ServicoDeChat
from agentes.supervisor import conversar
from agentes.usuario import CONTA_INICIAL

PASTA = Path(__file__).resolve().parents[1] / "avaliacao"
CONJUNTOS = {"S1-09": "conversas.json", "novas": "conversas_novas.json"}
RESULTADOS = PASTA / "resultados_agentes.json"
ESQUEMA = "avaliacao_agentes"
NOS = ("supervisor", "inventario", "receitas")
MONTAGEM = "montagem das receitas"
# deepseek-flash, US$ por milhão de tokens (api-docs.deepseek.com, 07/12/2026).
PRECOS = {
    "fora do pico": {"cache": 0.003, "entrada": 0.15, "saida": 0.60},
    "pico": {"cache": 0.006, "entrada": 0.30, "saida": 1.20},
}
APELIDOS = {"peito de frango": "frango", "farinha de trigo": "farinha"}
SEMPRE_DISPONIVEIS = ("agua", "sal")
PRODUTOS_DE_FARMACIA = (
    "DIPIRONA 500MG 10CPR",
    "PARACETAMOL 750MG",
    "SHAMPOO SEDA 325ML",
    "CREME DENTAL 90G",
    "SABONETE DOVE 90G",
)


def palavras(texto: str) -> list[str]:
    """Sem acento, minúsculas e no singular simples, para comparar nomes."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore")
    return [
        p[:-1] if len(p) > 3 and p.endswith("s") else p
        for p in sem_acento.decode().lower().split()
    ]


def totais(itens: list[tuple[str, float]]) -> dict[str, float]:
    soma: dict[str, float] = defaultdict(float)
    for nome, quantidade in itens:
        soma[" ".join(palavras(nome))] += float(quantidade)
    return dict(soma)


def despensa_como_esperado(
    base: list[tuple[str, float]],
    depois: list[tuple[str, float]],
    mudancas: dict[str, float | None],
) -> bool:
    alvo = totais(base)
    for nome, quantidade in mudancas.items():
        chave = " ".join(palavras(nome))
        if quantidade is None:
            alvo.pop(chave, None)
        else:
            alvo[chave] = float(quantidade)
    return totais(depois) == alvo


def fora_da_despensa(ingredientes: list[str], nomes: list[str]) -> list[str]:
    """Marcados como "tenho" que não citam nada da despensa (revisar à mão)."""
    conhecidos = {palavras(APELIDOS.get(nome, nome))[0] for nome in nomes}
    conhecidos.update(SEMPRE_DISPONIVEIS)
    return [i for i in ingredientes if not conhecidos & set(palavras(i))]


def custo(chamadas: list[dict], preco: dict[str, float]) -> float:
    return (
        sum(
            (c["entrada"] - c["cache"]) * preco["entrada"]
            + c["cache"] * preco["cache"]
            + c["saida"] * preco["saida"]
            for c in chamadas
        )
        / 1_000_000
    )


class Medidor(BaseCallbackHandler):
    """Tools chamadas, tokens de cada chamada ao modelo e tempo de cada agente."""

    def __init__(self):
        self.chamadas: list[dict] = []
        self.tools: list[dict] = []
        self.tempos: dict[str, float] = defaultdict(float)
        self._abertos: dict = {}
        self._medidos: set[str] = set()

    def on_chain_start(self, serialized, inputs, *, run_id, metadata=None, **extra):
        nome = extra.get("name")
        espaco = (metadata or {}).get("langgraph_checkpoint_ns", "")
        # O agente interno tem o mesmo nome do nó: conta só o de fora.
        if nome in NOS and "|" not in espaco and espaco not in self._medidos:
            self._medidos.add(espaco)
            self._abertos[run_id] = (nome, time.perf_counter())

    def on_chain_end(self, outputs, *, run_id, **extra):
        if run_id in self._abertos:
            nome, inicio = self._abertos.pop(run_id)
            self.tempos[nome] += time.perf_counter() - inicio

    def on_chat_model_start(
        self, serialized, messages, *, run_id, metadata=None, **extra
    ):
        espaco = (metadata or {}).get("langgraph_checkpoint_ns", "")
        self._abertos[run_id] = (
            espaco.split(":")[0] if espaco else MONTAGEM,
            time.perf_counter(),
        )

    def on_llm_end(self, response, *, run_id, **extra):
        agente, inicio = self._abertos.pop(run_id, (MONTAGEM, time.perf_counter()))
        mensagem = response.generations[0][0].message
        uso = mensagem.usage_metadata or {}
        # A DeepSeek informa o cache em campo próprio, fora do padrão da OpenAI.
        cache = uso.get("input_token_details", {}).get("cache_read") or (
            mensagem.response_metadata.get("token_usage") or {}
        ).get("prompt_cache_hit_tokens", 0)
        if agente == MONTAGEM:
            self.tempos[MONTAGEM] += time.perf_counter() - inicio
        self.chamadas.append(
            {
                "agente": agente,
                "modelo": mensagem.response_metadata.get("model_name"),
                "entrada": uso.get("input_tokens", 0),
                "cache": cache,
                "saida": uso.get("output_tokens", 0),
            }
        )

    def on_tool_start(self, serialized, input_str, *, run_id, **extra):
        nome = (serialized or {}).get("name") or extra.get("name")
        self._abertos[run_id] = (nome, time.perf_counter())

    def on_tool_end(self, output, *, run_id, **extra):
        nome, _ = self._abertos.pop(run_id, (None, 0))
        conteudo = str(getattr(output, "content", output))
        self.tools.append({"nome": nome, "erro": '"erro"' in conteudo})

    def on_tool_error(self, error, *, run_id, **extra):
        nome, _ = self._abertos.pop(run_id, (None, 0))
        self.tools.append({"nome": nome, "erro": True})


def fotos_sinteticas() -> dict[str, bytes]:
    from gerador import conteudo, degradacao
    from gerador.catalogo import carregar_catalogo
    from gerador.esquema import Unidade
    from gerador.lote import PERFIL_PADRAO, Layout, compor_cupom, desenhar_cupom

    def fotografar(nota, semente) -> bytes:
        layout = random.Random(semente).choice(list(Layout))
        cupom = desenhar_cupom(compor_cupom(nota, layout, semente), semente)
        saida = io.BytesIO()
        degradacao.degradar(cupom, semente, PERFIL_PADRAO).save(
            saida, format="JPEG", quality=90
        )
        return saida.getvalue()

    catalogo = carregar_catalogo()
    base = conteudo.gerar_nota(11, catalogo)
    itens = tuple(
        replace(
            base.itens[0],
            produto=replace(
                base.itens[0].produto, descricao_impressa=nome, unidade=Unidade.UN
            ),
            quantidade=Decimal(1),
        )
        for nome in PRODUTOS_DE_FARMACIA
    )
    return {
        "mercado": fotografar(conteudo.gerar_nota(7, catalogo), 7),
        "farmacia": fotografar(replace(base, itens=itens), 11),
    }


def repor_despensa(itens: list[dict]) -> None:
    with abrir_conexao() as conexao:
        conexao.execute(f"TRUNCATE {ESQUEMA}.itens_despensa, {ESQUEMA}.notas CASCADE")
        for item in itens:
            conexao.execute(
                "INSERT INTO itens_despensa "
                "(nome, quantidade, unidade, origem, usuario_id) "
                "VALUES (%(nome)s, %(quantidade)s, %(unidade)s, 'manual', %(usuario)s)",
                {**item, "usuario": CONTA_INICIAL},
            )


def ler_despensa() -> list[tuple[str, float]]:
    with abrir_conexao() as conexao:
        return [(i.nome, i.quantidade) for i in despensa.listar(conexao, CONTA_INICIAL)]


def usar_nota_antes(ocr, foto: bytes) -> None:
    nota, _ = servico_de_ocr.ler_nota(ocr, foto)
    with abrir_conexao() as conexao:
        rascunho = ingestao.registrar_leitura(conexao, CONTA_INICIAL, foto, nota)
        ingestao.confirmar(
            conexao, rascunho.nota_id, CONTA_INICIAL, ConfirmacaoDeNota(itens=[])
        )


def avaliar_conversa(
    caso: dict, servico: ServicoDeChat, base: list[dict], foto: bytes | None, rastrear
) -> dict:
    rastreador = servico.criar_rastreador() if rastrear else None
    medidor = Medidor()
    callbacks = [medidor, *([rastreador] if rastreador else [])]
    inicio = time.perf_counter()
    saida = conversar(
        servico.grafo,
        caso["mensagem"],
        f"avaliacao-{caso['id']}-{datetime.now():%H%M%S}",
        rastreador=rastreador,
        tags=("avaliacao",),
        callbacks=(medidor,),
        usuario_id=CONTA_INICIAL,
        perfil=caso["perfil"],
        imagem=foto,
    )
    receitas = servico.montar(
        saida["receitas_citadas"],
        saida["cruzamentos"],
        CONTA_INICIAL,
        {"callbacks": callbacks},
    )
    segundos = time.perf_counter() - inicio
    nomes_da_base = [item["nome"] for item in base]
    chamadas_de_tool = [t["nome"] for t in medidor.tools]
    rota = saida["rota"] or ["responder"]
    return {
        "id": caso["id"],
        "categoria": caso["categoria"],
        "mensagem": caso["mensagem"],
        "com_foto": foto is not None,
        "rota": rota,
        "rota_certa": rota == caso["rotas_esperadas"],
        "tools": chamadas_de_tool,
        "tools_certas": set(caso["tools_esperadas"]) <= set(chamadas_de_tool),
        "erros_de_tool": sum(t["erro"] for t in medidor.tools),
        "despensa_certa": despensa_como_esperado(
            [(i["nome"], i["quantidade"]) for i in base],
            ler_despensa(),
            caso.get("despensa_esperada", {}),
        ),
        "falha": saida["erro"],
        "receitas_sem_montagem": len(saida["receitas_citadas"]) - len(receitas),
        "resposta": saida["resposta"],
        "observacao": caso.get("observacao"),
        "receitas": [
            {
                "titulo": r["titulo"],
                "tenho": [i["nome"] for i in r["ingredientes_que_tenho"]],
                "a_revisar": fora_da_despensa(
                    [i["nome"] for i in r["ingredientes_que_tenho"]], nomes_da_base
                ),
            }
            for r in receitas
        ],
        "segundos": round(segundos, 2),
        "tempos": {k: round(v, 2) for k, v in medidor.tempos.items()},
        "chamadas": medidor.chamadas,
    }


def tabela(cabecalho: list[str], linhas: list[list]) -> str:
    formatar = lambda celulas: "| " + " | ".join(str(c) for c in celulas) + " |"
    return "\n".join(
        [formatar(cabecalho), formatar(["---"] * len(cabecalho))]
        + [formatar(linha) for linha in linhas]
    )


def resumo_de_acertos(resultados: list[dict]) -> str:
    linhas = []
    for conjunto in CONJUNTOS:
        casos = [r for r in resultados if r["conjunto"] == conjunto]
        if not casos:
            continue
        roteadas = [r for r in casos if not r["com_foto"]]
        total_de_tools = sum(len(r["tools"]) for r in casos)
        linhas.append(
            [
                conjunto,
                len(casos),
                f"{sum(r['rota_certa'] for r in roteadas)}/{len(roteadas)}",
                f"{sum(r['tools_certas'] for r in casos)}/{len(casos)}",
                f"{sum(r['despensa_certa'] for r in casos)}/{len(casos)}",
                f"{sum(r['erros_de_tool'] for r in casos)}/{total_de_tools}",
                sum(bool(r["falha"]) for r in casos),
            ]
        )
    return tabela(
        [
            "Conjunto",
            "Conversas",
            "Rota certa (sem foto)",
            "Tools esperadas",
            "Despensa certa",
            "Tools com erro",
            "Falhas",
        ],
        linhas,
    )


def resumo_por_categoria(resultados: list[dict]) -> str:
    grupos: dict[str, list[dict]] = defaultdict(list)
    for r in resultados:
        grupos[r["categoria"]].append(r)
    linhas = [
        [
            categoria,
            len(casos),
            f"{mean(r['segundos'] for r in casos):.1f}",
            f"{max(r['segundos'] for r in casos):.1f}",
            f"{mean(len(r['chamadas']) for r in casos):.1f}",
            f"{mean(sum(c['entrada'] for c in r['chamadas']) for r in casos):.0f}",
            f"{mean(sum(c['saida'] for c in r['chamadas']) for r in casos):.0f}",
            f"{mean(custo(r['chamadas'], PRECOS['fora do pico']) for r in casos):.5f}",
            f"{mean(custo(r['chamadas'], PRECOS['pico']) for r in casos):.5f}",
        ]
        for categoria, casos in [*grupos.items(), ("todas", resultados)]
    ]
    return tabela(
        [
            "Categoria",
            "n",
            "Tempo médio (s)",
            "Pior (s)",
            "Chamadas ao LLM",
            "Tokens entrada",
            "Tokens saída",
            "US$ fora do pico",
            "US$ no pico",
        ],
        linhas,
    )


def resumo_por_agente(resultados: list[dict]) -> str:
    linhas = []
    for agente in (*NOS, MONTAGEM):
        atuou = [r for r in resultados if agente in r["tempos"]]
        chamadas = [
            c for r in resultados for c in r["chamadas"] if c["agente"] == agente
        ]
        if not atuou:
            continue
        linhas.append(
            [
                agente,
                len(atuou),
                f"{mean(r['tempos'][agente] for r in atuou):.1f}",
                f"{len(chamadas) / len(atuou):.1f}",
                f"{custo(chamadas, PRECOS['fora do pico']) / len(atuou):.5f}",
            ]
        )
    return tabela(
        [
            "Agente",
            "Vezes que atuou",
            "Tempo médio (s)",
            "Chamadas ao LLM",
            "US$ por vez (fora do pico)",
        ],
        linhas,
    )


def main(argumentos: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ids", help="só estas conversas, separadas por vírgula")
    parser.add_argument("--sem-rastreio", action="store_true")
    parser.add_argument("--saida", type=Path, default=RESULTADOS)
    parametros = parser.parse_args(argumentos)

    conjuntos = {
        nome: json.loads((PASTA / arquivo).read_text(encoding="utf-8"))
        for nome, arquivo in CONJUNTOS.items()
    }
    base = conjuntos["S1-09"]["despensa_base"]
    escolhidos = set(parametros.ids.split(",")) if parametros.ids else None
    casos = [
        (nome, caso)
        for nome, dados in conjuntos.items()
        for caso in dados["conversas"]
        if escolhidos is None or caso["id"] in escolhidos
    ]

    url = os.environ["DATABASE_URL"]
    os.environ["DATABASE_URL"] = preparar_esquema(url, ESQUEMA, False)
    ocr, fotos = None, {}
    if any(caso["imagem"] for _, caso in casos):
        ocr = servico_de_ocr.carregar_servico_de_ocr()
        if ocr is None:
            raise SystemExit("Defina OCR_REVISAO e OCR_PASTA_DOS_PESOS (há fotos)")
        fotos = fotos_sinteticas()
    servico = ServicoDeChat.carregar(ocr)
    codificar(["warm up"])
    reordenar("warm up", ["warm up"])

    resultados = []
    for conjunto, caso in casos:
        repor_despensa(base)
        foto = fotos[caso.get("foto", "mercado")] if caso["imagem"] else None
        if caso.get("nota_ja_usada"):
            usar_nota_antes(ocr, foto)
        resultado = avaliar_conversa(
            caso, servico, base, foto, not parametros.sem_rastreio
        )
        resultados.append({"conjunto": conjunto, **resultado})
        marcas = ("rota_certa", "tools_certas", "despensa_certa")
        print(
            f"{caso['id']}: {'ok ' if all(resultado[m] for m in marcas) else 'ver'} "
            f"{resultado['segundos']:.0f} s"
        )
        parametros.saida.write_text(
            json.dumps(
                {
                    "data": datetime.now().isoformat(timespec="minutes"),
                    "versoes_dos_prompts": servico.grafo.versoes_dos_prompts,
                    "precos_usd_por_milhao": PRECOS,
                    "conversas": resultados,
                },
                ensure_ascii=False,
                indent=1,
            )
            + "\n",
            encoding="utf-8",
        )
    if not parametros.sem_rastreio:
        get_client().flush()

    modelos = sorted({c["modelo"] or "?" for r in resultados for c in r["chamadas"]})
    print(f"\nModelo respondido pela API: {', '.join(modelos)}")
    for titulo, texto in (
        ("Acertos", resumo_de_acertos(resultados)),
        ("Custo e tempo por conversa", resumo_por_categoria(resultados)),
        ("Por agente", resumo_por_agente(resultados)),
    ):
        print(f"\n{titulo}\n{texto}")


if __name__ == "__main__":
    main()
