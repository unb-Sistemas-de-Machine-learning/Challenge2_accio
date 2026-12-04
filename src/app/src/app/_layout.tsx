import { Stack } from "expo-router";
import Navbar from "../components/navbar";
import { colors } from "../theme/colors";

export default function RootLayout() {
  return (
    <Stack
      screenOptions={{
        header: () => <Navbar />,
        contentStyle: { backgroundColor: colors.background },
      }}
    >
      <Stack.Screen name="index" options={{ title: "Início" }} />
      <Stack.Screen name="health" options={{ title: "Health" }} />
      <Stack.Screen name="despensa" options={{ title: "Despensa" }} />
      <Stack.Screen name="notas" options={{ title: "Notas" }} />
      <Stack.Screen name="ocr" options={{ title: "OCR" }} />
      <Stack.Screen name="chat" options={{ title: "Chat" }} />
      <Stack.Screen name="receitas" options={{ title: "Receitas" }} />
      <Stack.Screen name="perfil" options={{ title: "Perfil" }} />
    </Stack>
  );
}
