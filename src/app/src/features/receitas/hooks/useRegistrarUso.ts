import { useState } from "react";
import { useAutenticacao } from "../../../auth/ContextoAutenticacao";
import { registrarUsoDaReceita } from "../api";
import type { ReceitaDaResposta, UtilizacaoDeReceita } from "../types";

export function useRegistrarUso() {
  const { token, invalidarSessao } = useAutenticacao();
  const [registrando, setRegistrando] = useState(false);
  const [erro, setErro] = useState("");

  async function registrar(
    receita: ReceitaDaResposta,
    mostrarNutricao: boolean,
  ): Promise<UtilizacaoDeReceita | null> {
    setRegistrando(true);
    setErro("");
    try {
      return await registrarUsoDaReceita(
        { token, invalidarSessao },
        receita,
        mostrarNutricao,
      );
    } catch (falha) {
      setErro(
        falha instanceof Error
          ? falha.message
          : "Não foi possível registrar esta receita.",
      );
      return null;
    } finally {
      setRegistrando(false);
    }
  }

  return { registrando, erro, registrar };
}
