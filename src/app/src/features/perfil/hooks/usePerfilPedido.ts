import { useState } from "react";
import { separarItens } from "../../shared/listas";

export type PedidoDePerfil = {
  aversoes_alergias: string[];
  preferencias: string[];
};

export function usePerfilPedido() {
  const [aversoesAlergias, setAversoesAlergias] = useState("");
  const [preferencias, setPreferencias] = useState("");
  const [pedido, setPedido] = useState<PedidoDePerfil | null>(null);

  function prepararPedido() {
    setPedido({
      aversoes_alergias: separarItens(aversoesAlergias),
      preferencias: separarItens(preferencias),
    });
  }

  return {
    aversoesAlergias,
    setAversoesAlergias,
    preferencias,
    setPreferencias,
    pedido,
    prepararPedido,
  };
}
