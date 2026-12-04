export const DIFICULDADES = [
  { valor: "qualquer", titulo: "Qualquer" },
  { valor: "facil", titulo: "Fácil" },
  { valor: "media", titulo: "Média" },
  { valor: "dificil", titulo: "Difícil" },
] as const;

export type Dificuldade = (typeof DIFICULDADES)[number]["valor"];

export type PedidoDeReceitas = {
  produtos_preferidos: string[];
  dificuldade: Dificuldade;
  tempo_preparo_min: number;
  quantidade_pratos: number;
  criterios_nutricionais: string | null;
  orientacoes_adicionais: string | null;
};
