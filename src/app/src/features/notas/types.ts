import { UNIDADES } from "../despensa/types";
import type { Unidade } from "../despensa/types";

export type ItemLidoDaNota = {
  id: number;
  descricao: string;
  quantidade: number | null;
  unidade: Unidade;
  alimento: boolean | null;
};

export type RascunhoDaNota = {
  nota_id: number;
  status: "rascunho" | "confirmada" | "descartada";
  repetida: boolean;
  itens: ItemLidoDaNota[];
};

export type ItemConfirmacaoNota = {
  item_id: number;
  descricao: string;
  quantidade: number;
  unidade: Unidade;
};

function objeto(valor: unknown): Record<string, unknown> | null {
  return typeof valor === "object" && valor !== null
    ? (valor as Record<string, unknown>)
    : null;
}

function unidadeValida(valor: unknown): valor is Unidade {
  return (
    typeof valor === "string" &&
    (UNIDADES as readonly string[]).includes(valor)
  );
}

function statusValido(
  valor: unknown,
): valor is RascunhoDaNota["status"] {
  return (
    valor === "rascunho" ||
    valor === "confirmada" ||
    valor === "descartada"
  );
}

export function lerRascunhoDaNota(valor: unknown): RascunhoDaNota | null {
  const nota = objeto(valor);
  if (
    !nota ||
    typeof nota.nota_id !== "number" ||
    !statusValido(nota.status) ||
    typeof nota.repetida !== "boolean" ||
    !Array.isArray(nota.itens)
  ) {
    return null;
  }

  const itens: ItemLidoDaNota[] = [];
  for (const valorDoItem of nota.itens) {
    const item = objeto(valorDoItem);
    if (
      !item ||
      typeof item.id !== "number" ||
      !unidadeValida(item.unidade) ||
      (item.descricao !== undefined &&
        item.descricao !== null &&
        typeof item.descricao !== "string")
    ) {
      return null;
    }

    const quantidade =
      typeof item.quantidade === "number" &&
      Number.isFinite(item.quantidade) &&
      item.quantidade > 0
        ? item.quantidade
        : null;

    itens.push({
      id: item.id,
      descricao:
        typeof item.descricao === "string" ? item.descricao : "",
      quantidade,
      unidade: item.unidade,
      alimento: typeof item.alimento === "boolean" ? item.alimento : null,
    });
  }

  return {
    nota_id: nota.nota_id,
    status: nota.status,
    repetida: nota.repetida,
    itens,
  };
}
