import { useState } from "react";
import { File as ExpoFile } from "expo-file-system";
import * as ImagePicker from "expo-image-picker";
import { requisitarApi, mensagemDeFalha } from "../../../api/cliente";
import type { Mensagem } from "../../../components/Aviso";
import { useAutenticacao } from "../../../auth/ContextoAutenticacao";
import { selecionarFoto } from "../selecionarFoto";
import type { OrigemDaFoto } from "../selecionarFoto";
import { lerRascunhoDaNota } from "../types";
import type { ItemConfirmacaoNota, RascunhoDaNota } from "../types";

function mensagemDoErro(erro: unknown): string {
  return mensagemDeFalha(erro, "Não foi possível concluir. Tente de novo.");
}

function anexarImagem(formulario: FormData, imagem: ImagePicker.ImagePickerAsset) {
  if (imagem.file) {
    formulario.append(
      "imagem",
      imagem.file,
      imagem.fileName ?? `nota-${Date.now()}.jpg`,
    );
    return;
  }

  const arquivo = new ExpoFile(imagem.uri);
  formulario.append(
    "imagem",
    arquivo,
    imagem.fileName ?? arquivo.name ?? `nota-${Date.now()}.jpg`,
  );
}

export function useEnvioNota() {
  const { token, invalidarSessao } = useAutenticacao();
  const [aviso, setAviso] = useState<Mensagem | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [rascunho, setRascunho] = useState<RascunhoDaNota | null>(null);
  const [confirmando, setConfirmando] = useState(false);
  const [cancelando, setCancelando] = useState(false);
  const [erro, setErro] = useState("");

  async function requisitar(caminho: string, init?: RequestInit) {
    if (!token) throw new Error("Entre novamente para enviar uma nota.");
    return requisitarApi(caminho, token, init, invalidarSessao);
  }

  async function enviarImagem(imagem: ImagePicker.ImagePickerAsset) {
    const formulario = new FormData();
    anexarImagem(formulario, imagem);
    setEnviando(true);
    setErro("");
    setAviso(null);

    try {
      const resposta = await requisitar("/notas", {
        method: "POST",
        body: formulario,
      });

      const dados: unknown = await resposta.json();
      const novoRascunho = lerRascunhoDaNota(dados);
      if (!novoRascunho) {
        throw new Error("A API retornou um rascunho de nota inválido.");
      }
      if (novoRascunho.status !== "rascunho") {
        setAviso({
          tom: "info",
          texto: `Esta nota já foi enviada e está ${novoRascunho.status}.`,
        });
        return;
      }

      setRascunho(novoRascunho);
    } catch (erro) {
      setAviso({
        tom: "danger",
        texto: `Não consegui ler a nota. Você pode tentar outra foto. Detalhe: ${mensagemDoErro(erro)}`,
      });
    } finally {
      setEnviando(false);
    }
  }

  async function enviarExemplo() {
    const resposta = await fetch("/exemplos/nota.jpg");
    const file = new File([await resposta.blob()], "nota-exemplo.jpg", {
      type: "image/jpeg",
    });
    await enviarImagem({ file } as ImagePicker.ImagePickerAsset);
  }

  async function concluirNota(
    itens: ItemConfirmacaoNota[],
  ): Promise<boolean> {
    if (!rascunho) return false;
    setConfirmando(true);
    setErro("");

    try {
      const resposta = await requisitar(
        `/notas/${rascunho.nota_id}/confirmar`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ itens }),
        },
      );

      const dados: unknown = await resposta.json();
      const confirmacao =
        typeof dados === "object" && dados !== null
          ? (dados as Record<string, unknown>).itens_na_despensa
          : null;
      if (!Array.isArray(confirmacao)) {
        throw new Error("A API retornou uma confirmação de nota inválida.");
      }

      const itensAdicionados = confirmacao.length;
      setRascunho(null);
      setAviso({
        tom: "success",
        texto:
          itensAdicionados === 1
            ? "1 item adicionado à despensa."
            : `${itensAdicionados} itens adicionados à despensa.`,
      });
      return true;
    } catch (falha) {
      setErro(`Não foi possível concluir a nota: ${mensagemDoErro(falha)}`);
      return false;
    } finally {
      setConfirmando(false);
    }
  }

  async function cancelarNota(): Promise<boolean> {
    if (!rascunho) return false;
    setCancelando(true);
    setErro("");

    try {
      await requisitar(`/notas/${rascunho.nota_id}/descartar`, {
        method: "POST",
      });
      setRascunho(null);
      setAviso({ tom: "info", texto: "Revisão cancelada. Nada entrou na despensa." });
      return true;
    } catch (falha) {
      setErro(`Não foi possível cancelar a nota: ${mensagemDoErro(falha)}`);
      return false;
    } finally {
      setCancelando(false);
    }
  }

  async function escolherFoto(origem: OrigemDaFoto) {
    setAviso(null);
    setErro("");

    const selecao = await selecionarFoto(origem);
    if (!selecao) return;
    if ("aviso" in selecao) {
      setAviso({ tom: "warning", texto: selecao.aviso });
      return;
    }
    await enviarImagem(selecao.imagem);
  }

  async function abrirRascunho(notaId: number) {
    setAviso(null);
    setErro("");

    try {
      const resposta = await requisitar(`/notas/${notaId}`);
      const novoRascunho = lerRascunhoDaNota(await resposta.json());
      if (!novoRascunho) {
        throw new Error("A API retornou um rascunho de nota inválido.");
      }
      setRascunho(novoRascunho);
    } catch (falha) {
      setAviso({
        tom: "danger",
        texto: `Não foi possível abrir a revisão: ${mensagemDoErro(falha)}`,
      });
    }
  }

  return {
    enviarExemplo,
    aviso,
    enviando,
    rascunho,
    confirmando,
    cancelando,
    erro,
    escolherFoto,
    abrirRascunho,
    concluirNota,
    cancelarNota,
  };
}
