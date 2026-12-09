import ReceitaResultadoModal from "../../../features/receitas/components/ReceitaResultadoModal";
import ReceitasForm from "../../../features/receitas/components/ReceitasForm";
import {
  abrirPreparo,
  abrirUltimasReceitas,
} from "../../../features/receitas/navigation";
import { useRegistrarUso } from "../../../features/receitas/hooks/useRegistrarUso";
import { usePedidoReceitas } from "../../../features/receitas/hooks/usePedidoReceitas";

export default function ReceitasPage() {
  const receitas = usePedidoReceitas();
  const uso = useRegistrarUso();

  async function fazerReceita() {
    if (!receitas.receita) return;
    const registro = await uso.registrar(receitas.receita, receitas.mostrarNutricao);
    if (!registro) return;
    receitas.fecharModal();
    abrirPreparo(registro);
  }

  return (
    <>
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
        buscando={receitas.buscando}
        onPrepararPedido={receitas.prepararPedido}
        onVerUltimas={abrirUltimasReceitas}
      />
      {receitas.receita ? (
        <ReceitaResultadoModal
          receita={receitas.receita}
          mostrarNutricao={receitas.mostrarNutricao}
          onFechar={receitas.fecharModal}
          onFazer={() => void fazerReceita()}
          fazendo={uso.registrando}
          erroAoFazer={uso.erro}
        />
      ) : null}
    </>
  );
}
