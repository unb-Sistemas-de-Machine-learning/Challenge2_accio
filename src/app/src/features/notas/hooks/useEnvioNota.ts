import { useState } from "react";
import { File as ExpoFile } from "expo-file-system";
import * as ImagePicker from "expo-image-picker";

const API = process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000";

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

function mensagemDoErro(erro: unknown): string {
  return erro instanceof Error ? erro.message : String(erro);
}

export function useEnvioNota() {
  const [resultado, setResultado] = useState("");
  const [enviando, setEnviando] = useState(false);

  async function enviarImagem(imagem: ImagePicker.ImagePickerAsset) {
    const formulario = new FormData();
    anexarImagem(formulario, imagem);
    setEnviando(true);
    setResultado("Enviando a foto da nota...");

    try {
      const resposta = await fetch(`${API}/notas`, {
        method: "POST",
        body: formulario,
      });
      const detalhe = await resposta.text();
      setResultado(
        resposta.ok
          ? `Foto enviada para POST /notas.\n${detalhe}`
          : `Falha ao enviar a foto (${resposta.status}).\n${detalhe}`,
      );
    } catch (erro) {
      setResultado(`Não foi possível enviar a foto: ${mensagemDoErro(erro)}`);
    } finally {
      setEnviando(false);
    }
  }

  async function escolherFoto(origem: "galeria" | "camera") {
    setResultado("");

    try {
      if (origem === "camera") {
        const permissao = await ImagePicker.requestCameraPermissionsAsync();
        if (!permissao.granted) {
          setResultado("Permita o acesso à câmera para tirar uma foto da nota.");
          return;
        }
      } else {
        const permissao = await ImagePicker.requestMediaLibraryPermissionsAsync();
        if (!permissao.granted) {
          setResultado("Permita o acesso às fotos para anexar uma nota.");
          return;
        }
      }

      const selecao =
        origem === "camera"
          ? await ImagePicker.launchCameraAsync({ mediaTypes: ["images"], quality: 0.8 })
          : await ImagePicker.launchImageLibraryAsync({
              mediaTypes: ["images"],
              quality: 0.8,
            });

      if (!selecao.canceled) {
        await enviarImagem(selecao.assets[0]);
      }
    } catch (erro) {
      setResultado(
        `Não foi possível abrir ${
          origem === "camera" ? "a câmera" : "as fotos"
        }: ${mensagemDoErro(erro)}`,
      );
    }
  }

  return { resultado, enviando, escolherFoto };
}
