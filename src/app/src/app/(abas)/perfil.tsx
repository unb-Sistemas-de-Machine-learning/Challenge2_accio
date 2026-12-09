import { useState } from "react";
import { useAutenticacao } from "../../auth/ContextoAutenticacao";
import PerfilForm from "../../features/perfil/components/PerfilForm";
import { usePerfilPedido } from "../../features/perfil/hooks/usePerfilPedido";
import { mensagemDeFalha } from "../../api/cliente";

export default function PerfilPage() {
  const perfil = usePerfilPedido();
  const { usuario, sair } = useAutenticacao();
  const [saindo, setSaindo] = useState(false);
  const [erroSessao, setErroSessao] = useState("");

  async function encerrarSessao() {
    setSaindo(true);
    setErroSessao("");
    try {
      await sair();
    } catch (falha) {
      setErroSessao(
        mensagemDeFalha(falha, "Não foi possível encerrar a sessão."),
      );
    } finally {
      setSaindo(false);
    }
  }

  return (
    <PerfilForm
      email={usuario?.email ?? ""}
      perfil={perfil.perfil}
      setPerfil={perfil.setPerfil}
      aversoesAlergias={perfil.aversoesAlergias}
      setAversoesAlergias={perfil.setAversoesAlergias}
      preferencias={perfil.preferencias}
      setPreferencias={perfil.setPreferencias}
      carregando={perfil.carregando}
      carregado={perfil.carregado}
      onTentarCarregar={perfil.tentarCarregar}
      salvando={perfil.salvando}
      saindo={saindo}
      erro={perfil.erro}
      resultado={perfil.resultado}
      erroSessao={erroSessao}
      onSalvar={() => void perfil.salvar()}
      onSair={() => void encerrarSessao()}
    />
  );
}
