import { Stack } from "expo-router";
import { ActivityIndicator, Text, View } from "react-native";
import AppButton from "../components/AppButton";
import Navbar from "../components/navbar";
import { colors } from "../theme/colors";
import {
  ProvedorAutenticacao,
  useAutenticacao,
} from "../auth/ContextoAutenticacao";

export default function RootLayout() {
  return (
    <ProvedorAutenticacao>
      <NavegacaoAutenticada />
    </ProvedorAutenticacao>
  );
}

function NavegacaoAutenticada() {
  const { estado, erro, restaurarSessao } = useAutenticacao();
  if (estado === "carregando") {
    return (
      <View
        style={{
          flex: 1,
          justifyContent: "center",
          alignItems: "center",
          backgroundColor: colors.background,
        }}
      >
        <ActivityIndicator size="large" color={colors.primaryPressed} />
      </View>
    );
  }
  if (estado === "erro") {
    return (
      <View
        style={{
          flex: 1,
          justifyContent: "center",
          padding: 24,
          gap: 16,
          backgroundColor: colors.background,
        }}
      >
        <Text style={{ color: colors.text, fontSize: 18, fontWeight: "bold" }}>
          Não foi possível restaurar sua sessão
        </Text>
        <Text style={{ color: colors.danger }}>{erro}</Text>
        <AppButton
          title="Tentar novamente"
          onPress={() => void restaurarSessao()}
        />
      </View>
    );
  }

  const autenticado = estado === "autenticado";
  return (
    <Stack
      screenOptions={{
        header: () => <Navbar />,
        contentStyle: { backgroundColor: colors.background },
      }}
    >
      <Stack.Protected guard={autenticado} redirectTo="/login">
        <Stack.Screen name="index" options={{ title: "Início" }} />
        <Stack.Screen name="health" options={{ title: "Health" }} />
        <Stack.Screen name="despensa" options={{ title: "Despensa" }} />
        <Stack.Screen name="chat" options={{ title: "Chat" }} />
        <Stack.Screen name="receitas" options={{ title: "Receitas" }} />
        <Stack.Screen name="perfil" options={{ title: "Perfil" }} />
        <Stack.Screen name="notas" options={{ title: "Notas" }} />
      </Stack.Protected>
      <Stack.Protected guard={!autenticado} redirectTo="/">
        <Stack.Screen name="login" options={{ headerShown: false }} />
        <Stack.Screen name="cadastro" options={{ headerShown: false }} />
      </Stack.Protected>
    </Stack>
  );
}
