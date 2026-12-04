import { useState } from "react";
import { separarItens } from "../../shared/listas";
import { Dificuldade, PedidoDeReceitas } from "../types";

export function usePedidoReceitas() {
  const [produtos, setProdutos] = useState("");
  const [dificuldade, setDificuldade] = useState<Dificuldade>("qualquer");
  const [tempoPreparo, setTempoPreparo] = useState("30");
  const [quantidadePratos, setQuantidadePratos] = useState("2");
  const [criteriosNutricionais, setCriteriosNutricionais] = useState("");
  const [orientacoesAdicionais, setOrientacoesAdicionais] = useState("");
  const [erro, setErro] = useState("");
  const [pedido, setPedido] = useState<PedidoDeReceitas | null>(null);

  function prepararPedido() {
    const tempo = Number(tempoPreparo);
    const pratos = Number(quantidadePratos);

    if (!Number.isInteger(tempo) || tempo <= 0) {
      setErro("Informe um tempo de preparo em minutos maior que zero.");
      setPedido(null);
      return;
    }
    if (!Number.isInteger(pratos) || pratos <= 0) {
      setErro("Informe uma quantidade de pratos maior que zero.");
      setPedido(null);
      return;
    }

    setErro("");
    setPedido({
      produtos_preferidos: separarItens(produtos),
      dificuldade,
      tempo_preparo_min: tempo,
      quantidade_pratos: pratos,
      criterios_nutricionais: criteriosNutricionais.trim() || null,
      orientacoes_adicionais: orientacoesAdicionais.trim() || null,
    });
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
    pedido,
    prepararPedido,
  };
}
