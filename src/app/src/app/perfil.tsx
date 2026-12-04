import PerfilForm from "../features/perfil/components/PerfilForm";
import { usePerfilPedido } from "../features/perfil/hooks/usePerfilPedido";

export default function PerfilPage() {
  const perfil = usePerfilPedido();

  return (
    <PerfilForm
      aversoesAlergias={perfil.aversoesAlergias}
      setAversoesAlergias={perfil.setAversoesAlergias}
      preferencias={perfil.preferencias}
      setPreferencias={perfil.setPreferencias}
      pedido={perfil.pedido}
      onPrepararPedido={perfil.prepararPedido}
    />
  );
}
