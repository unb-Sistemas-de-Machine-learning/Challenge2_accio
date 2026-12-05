import { useState } from "react";
import { DIFICULDADES } from "../types";
import type { Dificuldade, PedidoDeReceitas, ReceitaDaResposta } from "../types";
import { lerRespostaDoChat } from "../types";
import { separarItens } from "../../shared/listas";

const API = process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000";

async function detalheDaFalha(resposta: Response): Promise<string> {
  const texto = await resposta.text();
  if (!texto) return `Erro HTTP ${resposta.status}`;

  try {
    const dados: unknown = JSON.parse(texto);
    if (typeof dados === "object" && dados !== null) {
      const erro = dados as Record<string, unknown>;
      if (typeof erro.detalhe === "string") return erro.detalhe;
      if (typeof erro.detail === "string") return erro.detail;
    }
  } catch {
    return texto;
  }
  return texto;
}

function criarMensagem(pedido: PedidoDeReceitas): string {
  const dificuldade =
    DIFICULDADES.find((opcao) => opcao.valor === pedido.dificuldade)?.titulo ??
    pedido.dificuldade;
  const partes = [
    `Quero uma receita para ${pedido.quantidade_pratos} porções.`,
    `Produtos preferidos: ${
      pedido.produtos_preferidos.length
        ? pedido.produtos_preferidos.join(", ")
        : "sem preferência específica"
    }.`,
    `Dificuldade: ${dificuldade}.`,
    `Tempo máximo de preparo: ${pedido.tempo_preparo_min} minutos.`,
  ];

  if (pedido.criterios_nutricionais) {
    partes.push(`Critérios nutricionais: ${pedido.criterios_nutricionais}.`);
  }
  if (pedido.orientacoes_adicionais) {
    partes.push(`Outras orientações: ${pedido.orientacoes_adicionais}.`);
  }
  return partes.join(" ");
}

export function usePedidoReceitas() {
  const [produtos, setProdutos] = useState("");
  const [dificuldade, setDificuldade] = useState<Dificuldade>("qualquer");
  const [tempoPreparo, setTempoPreparo] = useState("30");
  const [quantidadePratos, setQuantidadePratos] = useState("2");
  const [criteriosNutricionais, setCriteriosNutricionais] = useState("");
  const [orientacoesAdicionais, setOrientacoesAdicionais] = useState("");
  const [erro, setErro] = useState("");
  const [buscando, setBuscando] = useState(false);
  const [receita, setReceita] = useState<ReceitaDaResposta | null>(null);

  async function prepararPedido() {
    const tempo = Number(tempoPreparo);
    const pratos = Number(quantidadePratos);

    if (!Number.isInteger(tempo) || tempo <= 0) {
      setErro("Informe um tempo de preparo em minutos maior que zero.");
      return;
    }
    if (!Number.isInteger(pratos) || pratos <= 0) {
      setErro("Informe uma quantidade de pratos maior que zero.");
      return;
    }

    const pedido: PedidoDeReceitas = {
      produtos_preferidos: separarItens(produtos),
      dificuldade,
      tempo_preparo_min: tempo,
      quantidade_pratos: pratos,
      criterios_nutricionais: criteriosNutricionais.trim() || null,
      orientacoes_adicionais: orientacoesAdicionais.trim() || null,
    };

    setErro("");
    setReceita(null);
    setBuscando(true);

    try {
      const resposta = await fetch(`${API}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          mensagem: criarMensagem(pedido),
          perfil: "nutricao",
          conversa_id: null,
          nota_id: null,
        }),
      });
      if (!resposta.ok) {
        throw new Error(await detalheDaFalha(resposta));
      }

      let dados: unknown;
      try {
        dados = await resposta.json();
      } catch {
        throw new Error("A API retornou uma resposta inválida.");
      }

      const resultado = lerRespostaDoChat(dados);
      if (!resultado) {
        throw new Error("A API retornou dados de receita em formato inválido.");
      }
      if (resultado.receitas_citadas.length === 0) {
        throw new Error("A API não retornou nenhuma receita.");
      }

      setReceita(resultado.receitas_citadas[0]);
    } catch (falha) {
      setErro(
        `Não foi possível buscar uma receita: ${
          falha instanceof Error ? falha.message : String(falha)
        }`,
      );
    } finally {
      setBuscando(false);
    }
  }

  return {
    produtos,
    setProdutos,
    dificuldade,
    setDificuldade,
    tempoPreparo,
    setTempoPreparo,
    quantidadePratos,
    setQuantidadePratos,
    criteriosNutricionais,
    setCriteriosNutricionais,
    orientacoesAdicionais,
    setOrientacoesAdicionais,
    erro,
    buscando,
    receita,
    fecharModal: () => setReceita(null),
    prepararPedido,
  };
}
