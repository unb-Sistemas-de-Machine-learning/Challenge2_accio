import { useRef, useState } from "react";
import { lerPerfilSalvo, requisitarApi } from "../../../api/cliente";
import type { PerfilSalvo } from "../../../api/cliente";
import { useAutenticacao } from "../../../auth/ContextoAutenticacao";
import { selecionarFoto } from "../../notas/selecionarFoto";
import type { OrigemDaFoto } from "../../notas/selecionarFoto";
import { lerRespostaDoChat } from "../../receitas/types";
import type { ReceitaDaResposta } from "../../receitas/types";

export type Mensagem = {
  id: number;
  autor: "voce" | "assistente";
  texto: string;
  receitas: ReceitaDaResposta[];
  mostrarNutricao: boolean;
};

// Vai em toda mensagem: a memória da conversa se perde se a API reiniciar.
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
  const conversaId = useRef<string | null>(null);
  const proximoId = useRef(0);

  function acrescentar(mensagem: Omit<Mensagem, "id">) {
    proximoId.current += 1;
    const id = proximoId.current;
    setMensagens((atuais) => [...atuais, { ...mensagem, id }]);
  }

  async function pedir(
    naTela: string,
    montarCorpo: (perfil: PerfilSalvo) => Record<string, string>,
  ): Promise<number | null> {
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
          }),
        },
        invalidarSessao,
      );
      const resultado = lerRespostaDoChat(await resposta.json());
      if (!resultado) {
        throw new Error("A API retornou uma resposta em formato inválido.");
      }

      conversaId.current = resultado.conversa_id;
      acrescentar({
        autor: "assistente",
        texto: resultado.resposta.replace(/\*\*/g, ""),
        receitas: resultado.receitas_citadas,
        mostrarNutricao:
          perfil.perfil === "nutricao" && resultado.rascunho_nota_id === null,
      });
      return resultado.rascunho_nota_id;
    } catch (falha) {
      setErro(
        `Não consegui responder agora. ${
          falha instanceof Error ? falha.message : String(falha)
        }`,
      );
      return null;
    } finally {
      setEnviando(false);
    }
  }

  async function enviar() {
    const pergunta = texto.trim();
    if (!pergunta || enviando) return;

    setTexto("");
    await pedir(pergunta, (perfil) => ({
      mensagem: comRestricoes(pergunta, perfil),
    }));
  }

  async function enviarFoto(origem: OrigemDaFoto): Promise<number | null> {
    if (enviando) return null;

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
      imagem_base64: base64,
    }));
  }

  return {
    mensagens,
    texto,
    setTexto,
    enviando,
    erro,
    enviar,
    enviarFoto,
  };
}
