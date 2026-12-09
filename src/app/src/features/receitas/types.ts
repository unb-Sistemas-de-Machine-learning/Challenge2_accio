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

export type ItemDescontado = {
  item_despensa_id: number;
  nome: string;
  quantidade_descontada: number;
  quantidade_restante: number;
  unidade: string;
};

export type ItemIgnorado = {
  nome: string;
  motivo: string;
};

export type ResultadoDeDesconto = {
  descontados: ItemDescontado[];
  ignorados: ItemIgnorado[];
};

export type UtilizacaoDeReceita = {
  id: number;
  usada_em: string;
  receita: ReceitaDaResposta;
  mostrar_nutricao: boolean;
  desconto: ResultadoDeDesconto | null;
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

export function lerReceitaDaResposta(valor: unknown): ReceitaDaResposta | null {
  const resposta = lerRespostaDoChat({
    conversa_id: "",
    resposta: "",
    receitas_citadas: [valor],
  });
  return resposta?.receitas_citadas[0] ?? null;
}

export function lerResultadoDeDesconto(valor: unknown): ResultadoDeDesconto | null {
  const resultado = objeto(valor);
  if (
    !resultado ||
    !Array.isArray(resultado.descontados) ||
    !Array.isArray(resultado.ignorados)
  ) {
    return null;
  }
  const descontados: ItemDescontado[] = [];
  for (const valorDoItem of resultado.descontados) {
    const item = objeto(valorDoItem);
    if (
      !item ||
      typeof item.item_despensa_id !== "number" ||
      typeof item.nome !== "string" ||
      typeof item.quantidade_descontada !== "number" ||
      typeof item.quantidade_restante !== "number" ||
      typeof item.unidade !== "string"
    ) {
      return null;
    }
    descontados.push({
      item_despensa_id: item.item_despensa_id,
      nome: item.nome,
      quantidade_descontada: item.quantidade_descontada,
      quantidade_restante: item.quantidade_restante,
      unidade: item.unidade,
    });
  }
  const ignorados: ItemIgnorado[] = [];
  for (const valorDoItem of resultado.ignorados) {
    const item = objeto(valorDoItem);
    if (!item || typeof item.nome !== "string" || typeof item.motivo !== "string") {
      return null;
    }
    ignorados.push({ nome: item.nome, motivo: item.motivo });
  }
  return { descontados, ignorados };
}

export function lerUtilizacaoDeReceita(valor: unknown): UtilizacaoDeReceita | null {
  const uso = objeto(valor);
  const receita = lerReceitaDaResposta(uso?.receita);
  const desconto =
    uso?.desconto === null ? null : lerResultadoDeDesconto(uso?.desconto);
  if (
    !uso ||
    typeof uso.id !== "number" ||
    typeof uso.usada_em !== "string" ||
    typeof uso.mostrar_nutricao !== "boolean" ||
    !receita ||
    (uso.desconto !== null && !desconto)
  ) {
    return null;
  }
  return {
    id: uso.id,
    usada_em: uso.usada_em,
    receita,
    mostrar_nutricao: uso.mostrar_nutricao,
    desconto,
  };
}

export function presencaDeIngredientes(receita: ReceitaDaResposta): string | null {
  const tem = receita.ingredientes_que_tenho.length;
  const total = tem + receita.ingredientes_que_faltam.length;
  return total ? `Você tem ${tem} de ${total} ingredientes` : null;
}
