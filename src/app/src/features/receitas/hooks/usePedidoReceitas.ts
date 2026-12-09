import { useState } from "react";
import {
  lerPerfilSalvo,
  requisitarApi,
  mensagemDeFalha,
} from "../../../api/cliente";
import { useAutenticacao } from "../../../auth/ContextoAutenticacao";
import { DIFICULDADES, lerRespostaDoChat } from "../types";
import type { Dificuldade, PedidoDeReceitas, ReceitaDaResposta } from "../types";
import { separarItens } from "../../shared/listas";

function criarMensagem(
  pedido: PedidoDeReceitas,
  perfil: { aversoes_alergias: string[]; preferencias: string[] },
): string {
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
  if (perfil.aversoes_alergias.length) {
    partes.push(
      `Alergias e alimentos a evitar: ${perfil.aversoes_alergias.join(", ")}.`,
    );
  }
  if (perfil.preferencias.length) {
    partes.push(`Preferências do usuário: ${perfil.preferencias.join(", ")}.`);
  }
  return partes.join(" ");
}

export function usePedidoReceitas() {
  const { token, invalidarSessao } = useAutenticacao();
  const [produtos, setProdutos] = useState("");
  const [dificuldade, setDificuldade] = useState<Dificuldade>("qualquer");
  const [tempoPreparo, setTempoPreparo] = useState("30");
  const [quantidadePratos, setQuantidadePratos] = useState("2");
  const [criteriosNutricionais, setCriteriosNutricionais] = useState("");
  const [orientacoesAdicionais, setOrientacoesAdicionais] = useState("");
  const [erro, setErro] = useState("");
  const [buscando, setBuscando] = useState(false);
  const [receita, setReceita] = useState<ReceitaDaResposta | null>(null);
  const [mostrarNutricao, setMostrarNutricao] = useState(false);

  async function prepararPedido() {
    const tempo = Number(tempoPreparo);
    const pratos = Number(quantidadePratos);

    if (!Number.isInteger(tempo) || tempo <= 0) {
      setErro("Informe um tempo de preparo em minutos maior que zero.");
      return;
    }
    if (!Number.isInteger(pratos) || pratos <= 0) {
      setErro("Informe uma quantidade de porções maior que zero.");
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
      if (!token) throw new Error("Entre novamente para buscar receitas.");
      const respostaPerfil = await requisitarApi(
        "/perfil",
        token,
        undefined,
        invalidarSessao,
      );
      const perfilSalvo = lerPerfilSalvo(await respostaPerfil.json());
      if (!perfilSalvo) {
        throw new Error("A API retornou preferências em formato inválido.");
      }

      const resposta = await requisitarApi(
        "/chat",
        token,
        {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          mensagem: criarMensagem(pedido, perfilSalvo),
          perfil: perfilSalvo.perfil,
          conversa_id: null,
          nota_id: null,
          salvar_historico: false,
        }),
        },
        invalidarSessao,
      );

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
        throw new Error("Nenhuma receita combinou com o pedido. Tente tirar alguma restrição.");
      }

      setMostrarNutricao(perfilSalvo.perfil === "nutricao");
      setReceita(resultado.receitas_citadas[0]);
    } catch (falha) {
      setErro(
        `Não foi possível buscar uma receita: ${
          mensagemDeFalha(falha, "Tente de novo em instantes.")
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
    mostrarNutricao,
    fecharModal: () => setReceita(null),
    prepararPedido,
  };
}
