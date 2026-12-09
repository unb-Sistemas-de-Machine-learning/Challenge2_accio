import { useCallback, useRef, useState } from "react";
import { useFocusEffect } from "expo-router";
import { lerPerfilSalvo, requisitarApi, mensagemDeFalha } from "../../../api/cliente";
import type { PerfilSalvo } from "../../../api/cliente";
import { useAutenticacao } from "../../../auth/ContextoAutenticacao";
import { selecionarFoto } from "../../notas/selecionarFoto";
import type { OrigemDaFoto } from "../../notas/selecionarFoto";
import { lerHistoricoChat } from "../types";
import type { MensagemChat } from "../types";
import { lerRespostaDoChat } from "../../receitas/types";

export type Mensagem = MensagemChat;

// Envia as restrições do perfil mesmo quando o agente não tem contexto anterior.
function comRestricoes(texto: string, perfil: PerfilSalvo): string {
  const notas = [];
  if (perfil.aversoes_alergias.length) {
    notas.push(`evitar ${perfil.aversoes_alergias.join(", ")}`);
  }
  if (perfil.preferencias.length) {
    notas.push(`preferências: ${perfil.preferencias.join(", ")}`);
  }
  return notas.length
    ? `${texto}\n(Do meu perfil, para sugestões de receita: ${notas.join("; ")}.)`
    : texto;
}

export function useChat() {
  const { token, invalidarSessao } = useAutenticacao();
  const [mensagens, setMensagens] = useState<Mensagem[]>([]);
  const [texto, setTexto] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState("");
  const [carregandoHistorico, setCarregandoHistorico] = useState(true);
  const [historicoCarregado, setHistoricoCarregado] = useState(false);
  const conversaId = useRef<string | null>(null);
  const proximoId = useRef(0);

  const carregarHistorico = useCallback(async () => {
    setCarregandoHistorico(true);
    setErro("");
    try {
      if (!token) throw new Error("Entre novamente para carregar o histórico.");
      const resposta = await requisitarApi(
        "/chat/historico",
        token,
        undefined,
        invalidarSessao,
      );
      const historico = lerHistoricoChat(await resposta.json());
      if (!historico) {
        throw new Error("A API retornou um histórico em formato inválido.");
      }
      conversaId.current = historico.conversaId;
      proximoId.current = historico.mensagens.reduce(
        (maior, mensagem) => Math.max(maior, mensagem.id),
        0,
      );
      setMensagens(historico.mensagens);
      setHistoricoCarregado(true);
    } catch (falha) {
      setErro(
        `Não consegui carregar o histórico. ${
          mensagemDeFalha(falha, "Tente de novo em instantes.")
        }`,
      );
      setHistoricoCarregado(false);
    } finally {
      setCarregandoHistorico(false);
    }
  }, [invalidarSessao, token]);

  useFocusEffect(
    useCallback(() => {
      void carregarHistorico();
    }, [carregarHistorico]),
  );

  function acrescentar(mensagem: Omit<Mensagem, "id">) {
    proximoId.current += 1;
    const id = proximoId.current;
    setMensagens((atuais) => [...atuais, { ...mensagem, id }]);
  }

  async function pedir(
    naTela: string,
    montarCorpo: (perfil: PerfilSalvo) => Record<string, string | boolean>,
  ): Promise<number | null> {
    if (!historicoCarregado || enviando) return null;
    setErro("");
    setEnviando(true);
    acrescentar({
      autor: "voce",
      texto: naTela,
      receitas: [],
      mostrarNutricao: false,
    });

    try {
      if (!token) throw new Error("Entre novamente para conversar.");
      const respostaPerfil = await requisitarApi(
        "/perfil",
        token,
        undefined,
        invalidarSessao,
      );
      const perfil = lerPerfilSalvo(await respostaPerfil.json());
      if (!perfil) {
        throw new Error("A API retornou preferências em formato inválido.");
      }

      const resposta = await requisitarApi(
        "/chat",
        token,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            ...montarCorpo(perfil),
            perfil: perfil.perfil,
            conversa_id: conversaId.current,
            nota_id: null,
            salvar_historico: true,
          }),
        },
        invalidarSessao,
      );
      const resultado = lerRespostaDoChat(await resposta.json());
      if (!resultado) {
        throw new Error("A API retornou uma resposta em formato inválido.");
      }

      conversaId.current = resultado.conversa_id;
      const textoDaResposta = resultado.resposta.replace(/\*\*/g, "").trim();
      acrescentar({
        autor: "assistente",
        texto:
          textoDaResposta ||
          (resultado.receitas_citadas.length
            ? "Separei estas receitas para você."
            : "Não consegui montar uma resposta agora. Pode reformular a pergunta?"),
        receitas: resultado.receitas_citadas,
        mostrarNutricao:
          perfil.perfil === "nutricao" && resultado.rascunho_nota_id === null,
      });
      return resultado.rascunho_nota_id;
    } catch (falha) {
      setErro(
        `Não consegui responder agora. ${
          mensagemDeFalha(falha, "Tente de novo em instantes.")
        }`,
      );
      return null;
    } finally {
      setEnviando(false);
    }
  }

  async function enviar() {
    const pergunta = texto.trim();
    if (!pergunta || enviando || !historicoCarregado) return;

    setTexto("");
    await pedir(pergunta, (perfil) => ({
      mensagem: comRestricoes(pergunta, perfil),
      texto_exibido: pergunta,
    }));
  }

  async function enviarFoto(origem: OrigemDaFoto): Promise<number | null> {
    if (enviando || !historicoCarregado) return null;

    const selecao = await selecionarFoto(origem, {
      base64: true,
      quality: 0.6,
    });
    if (!selecao) return null;
    if ("aviso" in selecao) {
      setErro(selecao.aviso);
      return null;
    }

    const { base64 } = selecao.imagem;
    if (!base64) {
      setErro("Não foi possível preparar a foto.");
      return null;
    }
    return pedir("Foto da nota", () => ({
      mensagem: "Segue a foto da minha nota.",
      texto_exibido: "Foto da nota",
      imagem_base64: base64,
    }));
  }

  return {
    mensagens,
    texto,
    setTexto,
    enviando,
    erro,
    carregandoHistorico,
    historicoCarregado,
    carregarHistorico,
    enviar,
    enviarFoto,
  };
}
