import ReceitasForm from "../features/receitas/components/ReceitasForm";
import { usePedidoReceitas } from "../features/receitas/hooks/usePedidoReceitas";

export default function ReceitasPage() {
  const receitas = usePedidoReceitas();

  return (
    <ReceitasForm
      produtos={receitas.produtos}
      setProdutos={receitas.setProdutos}
      dificuldade={receitas.dificuldade}
      setDificuldade={receitas.setDificuldade}
      tempoPreparo={receitas.tempoPreparo}
      setTempoPreparo={receitas.setTempoPreparo}
      quantidadePratos={receitas.quantidadePratos}
      setQuantidadePratos={receitas.setQuantidadePratos}
      criteriosNutricionais={receitas.criteriosNutricionais}
      setCriteriosNutricionais={receitas.setCriteriosNutricionais}
      orientacoesAdicionais={receitas.orientacoesAdicionais}
      setOrientacoesAdicionais={receitas.setOrientacoesAdicionais}
      erro={receitas.erro}
      pedido={receitas.pedido}
      onPrepararPedido={receitas.prepararPedido}
    />
  );
}
