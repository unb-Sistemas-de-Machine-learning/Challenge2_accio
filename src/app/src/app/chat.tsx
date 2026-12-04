import { useState } from "react";
import { Pressable, ScrollView, Text, TextInput, View } from "react-native";
import AppButton from "../components/AppButton";
import { colors } from "../theme/colors";

const API = process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000";

export default function ChatPage() {
  const [mensagem, setMensagem] = useState("O que posso cozinhar hoje com o que tenho?");
  const [perfil, setPerfil] = useState("pratico");
  const [conversaId, setConversaId] = useState("");
  const [resultado, setResultado] = useState("");

  async function enviar() {
    try {
      const resposta = await fetch(`${API}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          mensagem,
          perfil,
          conversa_id: conversaId || null,
          nota_id: null,
        }),
      });
      setResultado(`POST /chat -> ${resposta.status}\n${await resposta.text()}`);
    } catch (erro) {
      setResultado(`erro: ${erro instanceof Error ? erro.message : String(erro)}`);
    }
  }

  return (
    <ScrollView contentContainerStyle={{ padding: 20, gap: 12 }}>
      <TextInput
        value={mensagem}
        onChangeText={setMensagem}
        multiline
        placeholder="Escreva sua mensagem"
        placeholderTextColor={colors.muted}
        style={{
          minHeight: 100,
          borderWidth: 1,
          borderColor: colors.border,
          borderRadius: 10,
          padding: 12,
          color: colors.text,
          backgroundColor: colors.surface,
          textAlignVertical: "top",
        }}
      />
      <View style={{ gap: 8 }}>
        <Text style={{ color: colors.text, fontWeight: "600" }}>Perfil</Text>
        <View style={{ flexDirection: "row", gap: 8 }}>
          {(["pratico", "nutricao"] as const).map((opcao) => (
            <Pressable
              key={opcao}
              accessibilityRole="button"
              accessibilityState={{ selected: perfil === opcao }}
              onPress={() => setPerfil(opcao)}
              style={{
                borderWidth: 1,
                borderColor: perfil === opcao ? colors.primary : colors.border,
                borderRadius: 10,
                paddingHorizontal: 14,
                paddingVertical: 10,
                backgroundColor:
                  perfil === opcao ? colors.primarySoft : colors.surface,
              }}
            >
              <Text style={{ color: colors.text }}>
                {opcao === "pratico" ? "Prático" : "Nutrição"}
              </Text>
            </Pressable>
          ))}
        </View>
      </View>
      <TextInput
        value={conversaId}
        onChangeText={setConversaId}
        placeholder="conversa_id (opcional)"
        placeholderTextColor={colors.muted}
        style={{
          borderWidth: 1,
          borderColor: colors.border,
          borderRadius: 10,
          padding: 12,
          color: colors.text,
          backgroundColor: colors.surface,
        }}
      />
      <AppButton title="POST /chat" onPress={enviar} />
      <Text selectable style={{ color: colors.text }}>{resultado}</Text>
    </ScrollView>
  );
}
