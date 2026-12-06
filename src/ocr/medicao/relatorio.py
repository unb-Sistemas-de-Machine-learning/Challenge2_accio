import json
from dataclasses import asdict
from pathlib import Path

from treino.avaliacao import Metricas, avaliar
from treino.dados import Amostra

FAIXAS_DE_ITENS = ((5, "1 a 5"), (10, "6 a 10"), (15, "11 a 15"), (None, "16 ou mais"))


def faixa_de_itens(quantidade: int) -> str:
    for limite, nome in FAIXAS_DE_ITENS:
        if limite is None or quantidade <= limite:
            return nome
    raise AssertionError("inalcançável")


def etiquetas_do_manifesto(
    pasta: Path, amostras: list[Amostra]
) -> dict[str, list[str]]:
    linhas = (pasta / "manifesto.jsonl").read_text(encoding="utf-8").splitlines()
    por_id = {m["id"]: m for m in map(json.loads, linhas)}
    notas = [por_id[amostra.imagem.stem] for amostra in amostras]
    return {
        "itens": [faixa_de_itens(n["itens"]) for n in notas],
        "perfil": [n["perfil"] for n in notas],
        "layout": [n["layout"] for n in notas],
    }


def medir(
    textos: list[str],
    esperados: list[dict],
    etiquetas: dict[str, list[str]] | None = None,
) -> dict:
    geral = avaliar(textos, esperados)
    grupos: dict[str, dict[str, dict]] = {}
    for dimensao, rotulos in (etiquetas or {}).items():
        if len(rotulos) != len(esperados):
            raise ValueError(
                f"etiquetas de '{dimensao}' com tamanho diferente das notas"
            )
        grupos[dimensao] = {}
        for rotulo in dict.fromkeys(rotulos):
            posicoes = [i for i, r in enumerate(rotulos) if r == rotulo]
            parcial: Metricas = avaliar(
                [textos[i] for i in posicoes], [esperados[i] for i in posicoes]
            )
            grupos[dimensao][rotulo] = asdict(parcial)
    return {"geral": asdict(geral), "grupos": grupos}


def _percentual(valor: float) -> str:
    return f"{valor:.0%}"


def resumir(relatorio: dict) -> str:
    def linha(nome: str, m: dict) -> str:
        return (
            f"{nome:<14}{m['notas']:>5}  {_percentual(m['json_valido']):>6}  "
            f"{_percentual(m['itens_lidos']):>6}  {_percentual(m['itens_proximos']):>6}  "
            f"{_percentual(m['quantidade_correta']):>6}  {_percentual(m['unidade_correta']):>6}  "
            f"{_percentual(m['data_correta']):>6}  {_percentual(m['chave_correta']):>6}  "
            f"{_percentual(m['notas_corretas']):>6}"
        )

    cabecalho = (
        f"{'':<14}{'notas':>5}  {'JSON':>6}  {'itens':>6}  {'próx.':>6}  "
        f"{'qtd':>6}  {'unid.':>6}  {'data':>6}  {'chave':>6}  {'nota':>6}"
    )
    linhas = [cabecalho, linha("geral", relatorio["geral"])]
    for dimensao, grupos in relatorio["grupos"].items():
        linhas.append(f"-- {dimensao}")
        linhas += [linha(f"  {nome}", m) for nome, m in grupos.items()]
    return "\n".join(linhas)
