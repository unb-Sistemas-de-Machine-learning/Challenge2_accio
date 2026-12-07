from app.servicos import despensa, ingestao
from app.servicos.ocr import ResultadoDoOcr
from conftest import USUARIO
from falsos import AgenteFalso, ModeloFalso, chamada
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessage, ToolMessage

from agentes.inventario import criar_agente_de_inventario
from agentes.supervisor import conversar, criar_supervisor

FOTO = b"bytes-da-foto"


class OcrFalso:
    def ler(self, conteudo):
        nota = {
            "data": "2026-11-20",
            "chave_acesso": None,
            "itens": [
                {"descricao": "LEITE INT 1L", "quantidade": 2, "unidade": "UN"},
                {"descricao": "DETERGENTE 500ML", "quantidade": 1, "unidade": "UN"},
            ],
        }
        return ResultadoDoOcr(nota=nota, motivo_da_invalidez=None, segundos=0.1)


class Espiao(BaseCallbackHandler):
    def __init__(self):
        self.visto = []

    def on_chain_start(self, serialized, inputs, **kwargs):
        self.visto.append((inputs, kwargs.get("metadata")))

    def on_tool_start(self, serialized, input_str, **kwargs):
        self.visto.append((input_str, kwargs.get("metadata"), kwargs.get("inputs")))


def _montar(abrir_conexao, *respostas):
    modelo = ModeloFalso(respostas=list(respostas))
    inventario = criar_agente_de_inventario(modelo, abrir_conexao, OcrFalso())
    return criar_supervisor(modelo, inventario, AgenteFalso("-")), modelo


def _resultado_das_tools(modelo) -> str:
    return " ".join(
        str(m.content) for m in modelo.recebido[-1] if isinstance(m, ToolMessage)
    )


def test_a_foto_vira_rascunho_separado_e_nada_entra_na_despensa(conexao, abrir_conexao):
    grafo, modelo = _montar(
        abrir_conexao, chamada("ler_nota"), AIMessage("Confira na revisão.")
    )
    espiao = Espiao()

    saida = conversar(
        grafo,
        "minha nota",
        "c1",
        usuario_id=USUARIO,
        imagem=FOTO,
        callbacks=(espiao,),
    )

    rascunho = ingestao.consultar(conexao, saida["rascunho_nota_id"], USUARIO)
    assert [i.alimento for i in rascunho.itens] == [None, False]
    assert despensa.listar(conexao, USUARIO) == []
    assert '"nao_sao_alimento": ["DETERGENTE 500ML"]' in _resultado_das_tools(modelo)
    assert "bytes-da-foto" not in str(modelo.recebido)
    assert "bytes-da-foto" not in str(espiao.visto)
    assert "bytes-da-foto" not in str(
        list(grafo.checkpointer.list({"configurable": {"thread_id": "c1"}}))
    )


def test_nota_ja_confirmada_avisa_e_nao_abre_revisao(conexao, abrir_conexao):
    grafo, modelo = _montar(
        abrir_conexao,
        chamada("ler_nota"),
        AIMessage("ok"),
        chamada("ler_nota"),
        AIMessage("Essa nota já foi usada."),
    )
    primeira = conversar(grafo, "nota", "c1", usuario_id=USUARIO, imagem=FOTO)
    conexao.execute(
        "UPDATE notas SET status = 'confirmada', confirmado_em = now() WHERE id = %s",
        (primeira["rascunho_nota_id"],),
    )

    segunda = conversar(grafo, "de novo", "c2", usuario_id=USUARIO, imagem=FOTO)

    assert segunda["rascunho_nota_id"] is None
    assert "já foi usada" in _resultado_das_tools(modelo)


def test_no_turno_da_foto_o_agente_nao_grava_direto_na_despensa(conexao, abrir_conexao):
    grafo, _ = _montar(
        abrir_conexao,
        chamada("adicionar_item", nome="leite", quantidade=2, unidade="UN"),
        AIMessage("ok"),
    )

    conversar(grafo, "adiciona tudo", "c1", usuario_id=USUARIO, imagem=FOTO)

    assert despensa.listar(conexao, USUARIO) == []
