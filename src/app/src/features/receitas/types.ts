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

export type ValoresNutricionaisReceita = {
  calorias_kcal: number | null;
  proteinas_g: number | null;
  carboidratos_g: number | null;
  gorduras_totais_g: number | null;
  gorduras_saturadas_g: number | null;
  fibras_g: number | null;
  acucares_g: number | null;
  sodio_mg: number | null;
  estimada: boolean;
};

export type IngredienteReceita = {
  nome: string;
  quantidade: string;
};

export type ReceitaDaResposta = {
  id: number;
  titulo: string;
  descricao: string;
  link: string | null;
  ingredientes_que_tenho: IngredienteReceita[];
  ingredientes_que_faltam: IngredienteReceita[];
  porcoes: number;
  tempo_preparo_min: number;
  modo_preparo: string[];
  valores_nutricionais: ValoresNutricionaisReceita;
};

export type RespostaDoChat = {
  conversa_id: string;
  resposta: string;
  receitas_citadas: ReceitaDaResposta[];
  rascunho_nota_id: number | null;
};

function objeto(valor: unknown): Record<string, unknown> | null {
  return typeof valor === "object" && valor !== null
    ? (valor as Record<string, unknown>)
    : null;
}

function lerIngredientes(valor: unknown): IngredienteReceita[] | null {
  if (!Array.isArray(valor)) return null;
  const ingredientes: IngredienteReceita[] = [];
  for (const valorDoIngrediente of valor) {
    const ingrediente = objeto(valorDoIngrediente);
    if (
      !ingrediente ||
      typeof ingrediente.nome !== "string" ||
      typeof ingrediente.quantidade !== "string"
    ) {
      return null;
    }
    ingredientes.push({
      nome: ingrediente.nome,
      quantidade: ingrediente.quantidade,
    });
  }
  return ingredientes;
}

function listaDeTextos(valor: unknown): valor is string[] {
  return Array.isArray(valor) && valor.every((item) => typeof item === "string");
}

function numeroOuNulo(valor: unknown): valor is number | null {
  return (
    valor === null || (typeof valor === "number" && Number.isFinite(valor))
  );
}

export function lerRespostaDoChat(valor: unknown): RespostaDoChat | null {
  const resposta = objeto(valor);
  if (
    !resposta ||
    typeof resposta.conversa_id !== "string" ||
    typeof resposta.resposta !== "string" ||
    !Array.isArray(resposta.receitas_citadas)
  ) {
    return null;
  }

  const receitas: ReceitaDaResposta[] = [];
  for (const valorDaReceita of resposta.receitas_citadas) {
    const receita = objeto(valorDaReceita);
    const nutricao = objeto(receita?.valores_nutricionais);
    const ingredientesQueTenho = lerIngredientes(
      receita?.ingredientes_que_tenho,
    );
    const ingredientesQueFaltam = lerIngredientes(
      receita?.ingredientes_que_faltam,
    );
    if (
      !receita ||
      typeof receita.id !== "number" ||
      typeof receita.titulo !== "string" ||
      typeof receita.descricao !== "string" ||
      (receita.link !== null && typeof receita.link !== "string") ||
      ingredientesQueTenho === null ||
      ingredientesQueFaltam === null ||
      typeof receita.porcoes !== "number" ||
      !Number.isInteger(receita.porcoes) ||
      receita.porcoes <= 0 ||
      typeof receita.tempo_preparo_min !== "number" ||
      !Number.isInteger(receita.tempo_preparo_min) ||
      !listaDeTextos(receita.modo_preparo) ||
      !nutricao ||
      !numeroOuNulo(nutricao.calorias_kcal) ||
      !numeroOuNulo(nutricao.proteinas_g) ||
      !numeroOuNulo(nutricao.carboidratos_g) ||
      !numeroOuNulo(nutricao.gorduras_totais_g) ||
      !numeroOuNulo(nutricao.gorduras_saturadas_g) ||
      !numeroOuNulo(nutricao.fibras_g) ||
      !numeroOuNulo(nutricao.acucares_g) ||
      !numeroOuNulo(nutricao.sodio_mg) ||
      typeof nutricao.estimada !== "boolean"
    ) {
      return null;
    }

    receitas.push({
      id: receita.id,
      titulo: receita.titulo,
      descricao: receita.descricao,
      link: receita.link,
      ingredientes_que_tenho: ingredientesQueTenho,
      ingredientes_que_faltam: ingredientesQueFaltam,
      porcoes: receita.porcoes,
      tempo_preparo_min: receita.tempo_preparo_min,
      modo_preparo: receita.modo_preparo,
      valores_nutricionais: {
        calorias_kcal: nutricao.calorias_kcal,
        proteinas_g: nutricao.proteinas_g,
        carboidratos_g: nutricao.carboidratos_g,
        gorduras_totais_g: nutricao.gorduras_totais_g,
        gorduras_saturadas_g: nutricao.gorduras_saturadas_g,
        fibras_g: nutricao.fibras_g,
        acucares_g: nutricao.acucares_g,
        sodio_mg: nutricao.sodio_mg,
        estimada: nutricao.estimada,
      },
    });
  }

  return {
    rascunho_nota_id:
      typeof resposta.rascunho_nota_id === "number"
        ? resposta.rascunho_nota_id
        : null,
    conversa_id: resposta.conversa_id,
    resposta: resposta.resposta,
    receitas_citadas: receitas,
  };
}

export function presencaDeIngredientes(receita: ReceitaDaResposta): string | null {
  const tem = receita.ingredientes_que_tenho.length;
  const total = tem + receita.ingredientes_que_faltam.length;
  return total ? `Você tem ${tem} de ${total} ingredientes` : null;
}
