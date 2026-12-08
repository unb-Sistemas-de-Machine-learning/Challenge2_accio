export const UNIDADES = ["UN", "KG", "G", "L", "ML", "PCT", "CX"] as const;

export type Unidade = (typeof UNIDADES)[number];

export type Produto = {
  id: number;
  nome: string;
  nome_tbca: string | null;
  quantidade: number;
  unidade: Unidade;
};

export type DadosProduto = {
  nome: string;
  nome_tbca: string | null;
  quantidade: number;
  unidade: Unidade;
};

export function isProduto(valor: unknown): valor is Produto {
  if (typeof valor !== "object" || valor === null) return false;
  const produto = valor as Record<string, unknown>;
  return (
    typeof produto.id === "number" &&
    typeof produto.nome === "string" &&
    (produto.nome_tbca === null || typeof produto.nome_tbca === "string") &&
    typeof produto.quantidade === "number" &&
    typeof produto.unidade === "string" &&
    (UNIDADES as readonly string[]).includes(produto.unidade)
  );
}

export function formatarQuantidade(quantidade: number, unidade: Unidade): string {
  return `${quantidade.toLocaleString("pt-BR")} ${unidade}`;
}
