import { lerReceitaDaResposta } from "../receitas/types";
import type { ReceitaDaResposta } from "../receitas/types";

export type MensagemChat = {
  id: number;
  autor: "voce" | "assistente";
  texto: string;
  receitas: ReceitaDaResposta[];
  mostrarNutricao: boolean;
};

export type HistoricoChat = {
  conversaId: string;
  mensagens: MensagemChat[];
};

function objeto(valor: unknown): Record<string, unknown> | null {
  return typeof valor === "object" && valor !== null
    ? (valor as Record<string, unknown>)
    : null;
}

function lerMensagem(valor: unknown): MensagemChat | null {
  const mensagem = objeto(valor);
  if (
    !mensagem ||
    typeof mensagem.id !== "number" ||
    !Number.isSafeInteger(mensagem.id) ||
    (mensagem.autor !== "voce" && mensagem.autor !== "assistente") ||
    typeof mensagem.texto !== "string" ||
    typeof mensagem.mostrar_nutricao !== "boolean" ||
    !Array.isArray(mensagem.receitas_citadas)
  ) {
    return null;
  }

  const receitas: ReceitaDaResposta[] = [];
  for (const valorDaReceita of mensagem.receitas_citadas) {
    const receita = lerReceitaDaResposta(valorDaReceita);
    if (!receita) return null;
    receitas.push(receita);
  }

  return {
    id: mensagem.id,
    autor: mensagem.autor,
    texto: mensagem.texto,
    receitas,
    mostrarNutricao: mensagem.mostrar_nutricao,
  };
}

export function lerHistoricoChat(valor: unknown): HistoricoChat | null {
  const historico = objeto(valor);
  if (
    !historico ||
    typeof historico.conversa_id !== "string" ||
    !Array.isArray(historico.mensagens)
  ) {
    return null;
  }

  const mensagens: MensagemChat[] = [];
  for (const valorDaMensagem of historico.mensagens) {
    const mensagem = lerMensagem(valorDaMensagem);
    if (!mensagem) return null;
    mensagens.push(mensagem);
  }
  return { conversaId: historico.conversa_id, mensagens };
}
