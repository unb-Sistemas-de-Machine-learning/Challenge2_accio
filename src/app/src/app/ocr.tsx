import { createElement, useState } from "react";
import { ScrollView, Text } from "react-native";
import { colors } from "../theme/colors";

const API = process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000";

export default function OcrPage() {
  const [resultado, setResultado] = useState("");

  async function enviar(event: any) {
    const arquivo = event.target.files?.[0];
    if (!arquivo) return;
    const form = new FormData();
    form.append("imagem", arquivo);
    try {
      const resposta = await fetch(`${API}/ocr`, { method: "POST", body: form });
      setResultado(`POST /ocr -> ${resposta.status}\n${await resposta.text()}`);
    } catch (erro) {
      setResultado(`erro: ${erro instanceof Error ? erro.message : String(erro)}`);
    }
  }

  return (
    <ScrollView contentContainerStyle={{ padding: 20, gap: 12 }}>
      {createElement("input", {
        type: "file",
        accept: "image/jpeg,image/png,image/webp",
        onChange: enviar,
        style: {
          color: colors.text,
          border: `1px solid ${colors.primary}`,
          borderRadius: 8,
          padding: 10,
          backgroundColor: colors.surface,
        },
      })}
      <Text selectable style={{ color: colors.text }}>{resultado}</Text>
    </ScrollView>
  );
}
