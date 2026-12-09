import { requisitarApi } from "../../api/cliente";
import type { ReceitaDaResposta, ResultadoDeDesconto, UtilizacaoDeReceita } from "./types";
import {
  lerResultadoDeDesconto,
  lerUtilizacaoDeReceita,
} from "./types";

type Sessao = {
  token: string | null;
  invalidarSessao: () => Promise<void>;
};

async function respostaJson(resposta: Response): Promise<unknown> {
  try {
    return await resposta.json();
  } catch {
    throw new Error("A API retornou uma resposta inválida.");
  }
}

function exigirToken(token: string | null): asserts token is string {
  if (!token) throw new Error("Entre novamente para continuar.");
}

export async function registrarUsoDaReceita(
  sessao: Sessao,
  receita: ReceitaDaResposta,
  mostrarNutricao: boolean,
): Promise<UtilizacaoDeReceita> {
  exigirToken(sessao.token);
  const resposta = await requisitarApi(
    "/receitas/usos",
    sessao.token,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        receita,
        mostrar_nutricao: mostrarNutricao,
      }),
    },
    sessao.invalidarSessao,
  );
  const uso = lerUtilizacaoDeReceita(await respostaJson(resposta));
  if (!uso) throw new Error("A API retornou um registro de receita inválido.");
  return uso;
}

export async function buscarUltimasReceitas(
  sessao: Sessao,
): Promise<UtilizacaoDeReceita[]> {
  exigirToken(sessao.token);
  const resposta = await requisitarApi(
    "/receitas/usos",
    sessao.token,
    undefined,
    sessao.invalidarSessao,
  );
  const dados = await respostaJson(resposta);
  if (!Array.isArray(dados)) {
    throw new Error("A API retornou um histórico de receitas inválido.");
  }
  const usos: UtilizacaoDeReceita[] = [];
  for (const dado of dados) {
    const uso = lerUtilizacaoDeReceita(dado);
    if (!uso) throw new Error("O histórico contém uma receita em formato inválido.");
    usos.push(uso);
  }
  return usos;
}

export async function previsualizarDesconto(
  sessao: Sessao,
  usoId: number,
): Promise<ResultadoDeDesconto> {
  exigirToken(sessao.token);
  const resposta = await requisitarApi(
    `/receitas/usos/${usoId}/previsualizar-desconto`,
    sessao.token,
    { method: "POST" },
    sessao.invalidarSessao,
  );
  const resultado = lerResultadoDeDesconto(await respostaJson(resposta));
  if (!resultado) throw new Error("A API retornou uma prévia inválida.");
  return resultado;
}

export async function descontarIngredientesDaDespensa(
  sessao: Sessao,
  usoId: number,
): Promise<ResultadoDeDesconto> {
  exigirToken(sessao.token);
  const resposta = await requisitarApi(
    `/receitas/usos/${usoId}/descontar`,
    sessao.token,
    { method: "POST" },
    sessao.invalidarSessao,
  );
  const resultado = lerResultadoDeDesconto(await respostaJson(resposta));
  if (!resultado) throw new Error("A API retornou um resultado de desconto inválido.");
  return resultado;
}
