from datetime import date

from app.erros import ErroDeApi
from app.modelos import (
    AtualizacaoDeItemDespensa,
    ItemDespensa,
    NovoItemDespensa,
    Unidade,
)
from app.servicos import despensa
from langchain_core.tools import BaseTool, tool
from pydantic import ValidationError

from agentes.banco import AbrirConexao

CAMPOS_VISIVEIS = {"id", "nome", "quantidade", "unidade", "validade"}


def _para_dict(item: ItemDespensa) -> dict:
    return item.model_dump(mode="json", include=CAMPOS_VISIVEIS)


def _erro(erro: Exception) -> dict:
    if isinstance(erro, ErroDeApi):
        return {"erro": erro.erro.detalhe}
    return {"erro": "dados inválidos: " + "; ".join(e["msg"] for e in erro.errors())}


def criar_consulta_da_despensa(abrir_conexao: AbrirConexao) -> BaseTool:
    @tool
    def consultar_despensa() -> list[dict]:
        """Lista tudo o que há na despensa do usuário, com id, nome, quantidade,
        unidade e validade (quando existe). Use para responder o que o usuário
        tem em casa e para achar o id de um item antes de alterá-lo ou removê-lo."""
        with abrir_conexao() as conexao:
            return [_para_dict(item) for item in despensa.listar(conexao)]

    return consultar_despensa


def criar_ferramentas_de_inventario(abrir_conexao: AbrirConexao) -> list[BaseTool]:
    consultar_despensa = criar_consulta_da_despensa(abrir_conexao)

    @tool
    def listar_vencimentos(dias: int = 3) -> list[dict]:
        """Lista os itens que já venceram ou vencem nos próximos `dias` dias
        (padrão 3), do mais urgente ao menos. Só aparecem itens com validade
        cadastrada."""
        with abrir_conexao() as conexao:
            itens = despensa.listar_vencimentos(conexao, dias)
            return [_para_dict(item) for item in itens]

    @tool
    def adicionar_item(
        nome: str,
        quantidade: float,
        unidade: Unidade,
        validade: date | None = None,
    ) -> dict:
        """Adiciona um item à despensa. `nome` em português, sem marca
        (ex.: "arroz"). `quantidade` maior que zero. `validade` em AAAA-MM-DD,
        opcional: só informe se o usuário disse."""
        try:
            novo = NovoItemDespensa(
                nome=nome, quantidade=quantidade, unidade=unidade, validade=validade
            )
            with abrir_conexao() as conexao:
                return _para_dict(despensa.adicionar(conexao, novo, origem="chat"))
        except (ErroDeApi, ValidationError) as erro:
            return _erro(erro)

    @tool
    def atualizar_item(
        item_id: int,
        quantidade: float | None = None,
        validade: date | None = None,
    ) -> dict:
        """Muda a quantidade e/ou a validade de um item que já está na despensa.
        `quantidade` é a **nova quantidade total** (não o quanto foi usado): se
        havia 6 ovos e o usuário usou 2, informe 4. Se a nova quantidade for
        zero, use remover_item. Descubra o `item_id` com consultar_despensa."""
        mudancas = {}
        if quantidade is not None:
            mudancas["quantidade"] = quantidade
        if validade is not None:
            mudancas["validade"] = validade
        try:
            atualizacao = AtualizacaoDeItemDespensa(**mudancas)
            with abrir_conexao() as conexao:
                item = despensa.atualizar(conexao, item_id, atualizacao)
            return _para_dict(item)
        except (ErroDeApi, ValidationError) as erro:
            return _erro(erro)

    @tool
    def remover_item(item_id: int) -> dict:
        """Remove um item da despensa (por exemplo, o que acabou). Descubra o
        `item_id` com consultar_despensa antes de remover."""
        try:
            with abrir_conexao() as conexao:
                despensa.remover(conexao, item_id)
            return {"removido": item_id}
        except ErroDeApi as erro:
            return _erro(erro)

    return [
        consultar_despensa,
        listar_vencimentos,
        adicionar_item,
        atualizar_item,
        remover_item,
    ]
