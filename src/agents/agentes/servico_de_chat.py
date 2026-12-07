"""O chat que a API expõe em POST /chat: supervisor, especialistas e receitas citadas."""

import os
from dataclasses import dataclass
from uuid import UUID

from agentes.banco import abrir_conexao
from agentes.codificador import codificar, reordenar
from agentes.config import carregar_configuracao
from agentes.inventario import criar_agente_de_inventario
from agentes.llm import criar_modelo
from agentes.rastreio import criar_cliente_langfuse, criar_rastreador
from agentes.receitas import criar_agente_de_receitas
from agentes.receitas_citadas import criar_montador_de_receitas
from agentes.supervisor import conversar, criar_supervisor

VARIAVEL_DO_AMBIENTE = "AMBIENTE_DO_CHAT"
AMBIENTE_PADRAO = "teste"


@dataclass
class ServicoDeChat:
    grafo: object
    montar: object
    criar_rastreador: object = None
    ambiente: str = AMBIENTE_PADRAO

    def responder(
        self,
        mensagem: str,
        conversa_id: str,
        usuario_id: UUID,
        perfil: str,
        imagem: bytes | None = None,
    ) -> dict:
        rastreador = self.criar_rastreador() if self.criar_rastreador else None
        saida = conversar(
            self.grafo,
            mensagem,
            f"{usuario_id}:{conversa_id}",
            rastreador=rastreador,
            ambiente=self.ambiente,
            tags=("app",),
            usuario_id=usuario_id,
            perfil=perfil,
            imagem=imagem,
        )
        receitas = self.montar(
            saida["receitas_citadas"],
            saida["cruzamentos"],
            usuario_id,
            {"callbacks": [rastreador]} if rastreador else None,
        )
        return {
            "resposta": saida["resposta"],
            "receitas_citadas": receitas,
            "rascunho_nota_id": saida["rascunho_nota_id"],
            "erro": saida["erro"],
        }

    @classmethod
    def carregar(cls, ocr=None) -> "ServicoDeChat":
        config = carregar_configuracao()
        llm = criar_modelo(config)
        grafo = criar_supervisor(
            llm,
            criar_agente_de_inventario(llm, abrir_conexao, ocr),
            criar_agente_de_receitas(llm, abrir_conexao, codificar, reordenar),
        )
        montar = criar_montador_de_receitas(llm, abrir_conexao)
        grafo.versoes_dos_prompts["receitas_citadas"] = montar.versao_do_prompt
        criar_cliente_langfuse(config)
        return cls(
            grafo=grafo,
            montar=montar,
            criar_rastreador=lambda: criar_rastreador(config),
            ambiente=os.getenv(VARIAVEL_DO_AMBIENTE, AMBIENTE_PADRAO),
        )
