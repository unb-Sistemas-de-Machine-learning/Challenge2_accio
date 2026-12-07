import * as ImagePicker from "expo-image-picker";

export type OrigemDaFoto = "galeria" | "camera";

export type Selecao =
  | { imagem: ImagePicker.ImagePickerAsset }
  | { aviso: string }
  | null;

export async function selecionarFoto(
  origem: OrigemDaFoto,
  opcoes: ImagePicker.ImagePickerOptions = {},
): Promise<Selecao> {
  const configuracao: ImagePicker.ImagePickerOptions = {
    mediaTypes: ["images"],
    quality: 0.8,
    ...opcoes,
  };

  try {
    if (origem === "camera") {
      const permissao = await ImagePicker.requestCameraPermissionsAsync();
      if (!permissao.granted) {
        return { aviso: "Permita o acesso à câmera para tirar uma foto da nota." };
      }
    } else {
      const permissao = await ImagePicker.requestMediaLibraryPermissionsAsync();
      if (!permissao.granted) {
        return { aviso: "Permita o acesso às fotos para anexar uma nota." };
      }
    }

    const selecao =
      origem === "camera"
        ? await ImagePicker.launchCameraAsync(configuracao)
        : await ImagePicker.launchImageLibraryAsync(configuracao);
    return selecao.canceled ? null : { imagem: selecao.assets[0] };
  } catch (falha) {
    const onde = origem === "camera" ? "a câmera" : "as fotos";
    const motivo = falha instanceof Error ? falha.message : String(falha);
    return { aviso: `Não foi possível abrir ${onde}: ${motivo}` };
  }
}
