from app.erros import ErroDeApi
from app.modelos import (
    AtualizacaoDeItemDespensa,
    ItemDespensa,
    NovoItemDespensa,
    RascunhoDeNota,
    StatusDaNota,
    Unidade,
)
from app.servicos import despensa, ingestao, porteiro
from app.servicos import ocr as servico_de_ocr
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool, tool
from pydantic import ValidationError

from agentes.banco import AbrirConexao
from agentes.usuario import usuario_da_execucao

CAMPOS_VISIVEIS = {"id", "nome", "quantidade", "unidade"}
SO_PELA_REVISAO = {
    "erro": "esta mensagem traz uma nota: os itens só entram pela tela de revisão"
}


def _foto(config: RunnableConfig) -> bytes | None:
    return config.get("configurable", {}).get("imagem")


def _resumo_da_nota(rascunho: RascunhoDeNota) -> dict:
    if rascunho.status != StatusDaNota.RASCUNHO:
        return {"aviso": f"esta nota já foi usada e está {rascunho.status.value}"}
    return {
        "rascunho_nota_id": rascunho.nota_id,
        "ja_enviada_antes": rascunho.repetida,
        "parece_de_mercado": porteiro.parece_de_mercado(
            [item.alimento for item in rascunho.itens]
        ),
        "itens_para_a_despensa": [
            item.descricao
            for item in rascunho.itens
            if item.alimento is not False and item.descricao
        ],
        "nao_sao_alimento": [
            item.descricao for item in rascunho.itens if item.alimento is False
        ],
        "itens_incompletos": sum(
            not item.descricao or item.quantidade is None for item in rascunho.itens
        ),
    }


def _para_dict(item: ItemDespensa) -> dict:
    return item.model_dump(mode="json", include=CAMPOS_VISIVEIS)


def _erro(erro: Exception) -> dict:
    if isinstance(erro, ErroDeApi):
        return {"erro": erro.erro.detalhe}
    return {"erro": "dados inválidos: " + "; ".join(e["msg"] for e in erro.errors())}


def criar_consulta_da_despensa(abrir_conexao: AbrirConexao) -> BaseTool:
    @tool
    def consultar_despensa(config: RunnableConfig) -> list[dict]:
        """Lista tudo o que há na despensa do usuário, com id, nome, quantidade
        e unidade. Use para responder o que o usuário tem em casa e para achar
        o id de um item antes de alterá-lo ou removê-lo."""
        usuario_id = usuario_da_execucao(config)
        with abrir_conexao() as conexao:
            return [_para_dict(item) for item in despensa.listar(conexao, usuario_id)]

    return consultar_despensa


def criar_ferramentas_de_inventario(
    abrir_conexao: AbrirConexao,
    ocr: servico_de_ocr.ServicoDeOcr | None = None,
) -> list[BaseTool]:
    consultar_despensa = criar_consulta_da_despensa(abrir_conexao)

    @tool
    def ler_nota(config: RunnableConfig) -> dict:
        """Lê a foto da nota fiscal anexada a esta mensagem, confere se ela já
        foi enviada e cria um rascunho. Nada entra na despensa: o usuário
        confere e confirma os itens na tela de revisão."""
        usuario_id = usuario_da_execucao(config)
        foto = _foto(config)
        if foto is None:
            return {"erro": "não há foto anexada a esta mensagem"}
        try:
            nota, _ = servico_de_ocr.ler_nota(ocr, foto)
            with abrir_conexao() as conexao:
                rascunho = ingestao.registrar_leitura(conexao, usuario_id, foto, nota)
        except ErroDeApi as erro:
            return _erro(erro)
        return _resumo_da_nota(rascunho)

    @tool
    def adicionar_item(
        nome: str, quantidade: float, unidade: Unidade, config: RunnableConfig
    ) -> dict:
        """Adiciona um item à despensa. `nome` em português, sem marca
        (ex.: "arroz"). `quantidade` maior que zero."""
        usuario_id = usuario_da_execucao(config)
        if _foto(config):
            return SO_PELA_REVISAO
        try:
            novo = NovoItemDespensa(nome=nome, quantidade=quantidade, unidade=unidade)
            with abrir_conexao() as conexao:
                item = despensa.adicionar(conexao, novo, usuario_id, origem="chat")
            return _para_dict(item)
        except (ErroDeApi, ValidationError) as erro:
            return _erro(erro)

    @tool
    def atualizar_item(item_id: int, quantidade: float, config: RunnableConfig) -> dict:
        """Muda a quantidade de um item que já está na despensa. `quantidade` é
        a **nova quantidade total** (não o quanto foi usado): se havia 6 ovos e
        o usuário usou 2, informe 4. Se a nova quantidade for zero, use
        remover_item. Descubra o `item_id` com consultar_despensa."""
        usuario_id = usuario_da_execucao(config)
        if _foto(config):
            return SO_PELA_REVISAO
        try:
            mudancas = AtualizacaoDeItemDespensa(quantidade=quantidade)
            with abrir_conexao() as conexao:
                item = despensa.atualizar(conexao, item_id, usuario_id, mudancas)
            return _para_dict(item)
        except (ErroDeApi, ValidationError) as erro:
            return _erro(erro)

    @tool
    def remover_item(item_id: int, config: RunnableConfig) -> dict:
        """Remove um item da despensa (por exemplo, o que acabou). Descubra o
        `item_id` com consultar_despensa antes de remover."""
        usuario_id = usuario_da_execucao(config)
        try:
            with abrir_conexao() as conexao:
                despensa.remover(conexao, item_id, usuario_id)
            return {"removido": item_id}
        except ErroDeApi as erro:
            return _erro(erro)

    return [
        consultar_despensa,
        adicionar_item,
        atualizar_item,
        remover_item,
        ler_nota,
    ]
