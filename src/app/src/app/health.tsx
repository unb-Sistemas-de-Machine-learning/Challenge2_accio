import { useEffect, useState } from "react";
import { ScrollView, Text } from "react-native";
import AppButton from "../components/AppButton";
import { colors } from "../theme/colors";

const API = process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000";

export default function HealthPage() {
  const [resultado, setResultado] = useState("...");

  async function verificar() {
    setResultado("verificando...");
    try {
      const resposta = await fetch(`${API}/health`);
      setResultado(`${resposta.status}\n${JSON.stringify(await resposta.json(), null, 2)}`);
    } catch (erro) {
      setResultado(`erro: ${erro instanceof Error ? erro.message : String(erro)}`);
    }
  }

  useEffect(() => {
    verificar();
  }, []);

  return (
    <ScrollView contentContainerStyle={{ padding: 20, gap: 12 }}>
      <AppButton title="GET /health" onPress={verificar} />
      <Text selectable style={{ color: colors.text }}>{resultado}</Text>
    </ScrollView>
  );
}
