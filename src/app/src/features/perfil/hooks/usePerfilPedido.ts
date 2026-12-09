import { useEffect, useState } from "react";
import {
  lerPerfilSalvo,
  requisitarApi,
  PerfilSalvo,
  mensagemDeFalha,
} from "../../../api/cliente";
import { useAutenticacao } from "../../../auth/ContextoAutenticacao";
import { separarItens } from "../../shared/listas";

export function usePerfilPedido() {
  const { token, invalidarSessao } = useAutenticacao();
  const [perfil, setPerfil] = useState<PerfilSalvo["perfil"]>("pratico");
  const [aversoesAlergias, setAversoesAlergias] = useState("");
  const [preferencias, setPreferencias] = useState("");
  const [carregando, setCarregando] = useState(true);
  const [carregado, setCarregado] = useState(false);
  const [tentativa, setTentativa] = useState(0);
  const [salvando, setSalvando] = useState(false);
  const [erro, setErro] = useState("");
  const [resultado, setResultado] = useState("");

  useEffect(() => {
    let ativo = true;

    async function carregar() {
      if (!token) {
        setErro("Entre novamente para carregar suas preferências.");
        setCarregando(false);
        return;
      }

      setCarregando(true);
      setCarregado(false);
      setErro("");
      setResultado("");
      try {
        const resposta = await requisitarApi(
          "/perfil",
          token,
          undefined,
          invalidarSessao,
        );
        const dados: unknown = await resposta.json();
        const salvo = lerPerfilSalvo(dados);
        if (!salvo) {
          throw new Error("A API retornou preferências em formato inválido.");
        }
        if (ativo) {
          setPerfil(salvo.perfil);
          setAversoesAlergias(salvo.aversoes_alergias.join(", "));
          setPreferencias(salvo.preferencias.join(", "));
          setCarregado(true);
        }
      } catch (falha) {
        if (ativo) {
          setErro(
            mensagemDeFalha(falha, "Não foi possível carregar suas preferências."),
          );
        }
      } finally {
        if (ativo) setCarregando(false);
      }
    }

    void carregar();
    return () => {
      ativo = false;
    };
  }, [token, invalidarSessao, tentativa]);

  async function salvar(): Promise<boolean> {
    // Sem as preferências carregadas, salvar gravaria listas vazias por cima das reais.
    if (!carregado) return false;
    if (!token) {
      setErro("Entre novamente para salvar suas preferências.");
      return false;
    }

    setSalvando(true);
    setErro("");
    setResultado("");
    try {
      const resposta = await requisitarApi(
        "/perfil",
        token,
        {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            perfil,
            aversoes_alergias: separarItens(aversoesAlergias),
            preferencias: separarItens(preferencias),
          }),
        },
        invalidarSessao,
      );
      const salvo = lerPerfilSalvo(await resposta.json());
      if (!salvo) {
        throw new Error("A API retornou preferências salvas em formato inválido.");
      }
      setResultado("Preferências salvas na sua conta.");
      return true;
    } catch (falha) {
      setErro(
        mensagemDeFalha(falha, "Não foi possível salvar suas preferências."),
      );
      return false;
    } finally {
      setSalvando(false);
    }
  }

  return {
    perfil,
    setPerfil,
    aversoesAlergias,
    setAversoesAlergias,
    preferencias,
    setPreferencias,
    carregando,
    carregado,
    tentarCarregar: () => setTentativa((valor) => valor + 1),
    salvando,
    erro,
    resultado,
    salvar,
  };
}
