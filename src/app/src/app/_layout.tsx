import { DarkTheme, DefaultTheme, Stack, ThemeProvider } from "expo-router";
import * as SplashScreen from "expo-splash-screen";
import { StatusBar } from "expo-status-bar";
import { useEffect, useState } from "react";
import { ActivityIndicator, View } from "react-native";
import { ProvedorAutenticacao, useAutenticacao } from "../auth/ContextoAutenticacao";
import Aviso from "../components/Aviso";
import Botao from "../components/Botao";
import Texto from "../components/Texto";
import { useBrandFonts, useTheme } from "../theme";
import { restaurarAparencia } from "../theme/aparencia";

void SplashScreen.preventAutoHideAsync();

export default function RootLayout() {
  const { loaded, error } = useBrandFonts();
  const { scheme, colors, sizes } = useTheme();
  const base = scheme === "dark" ? DarkTheme : DefaultTheme;
  const [aparenciaPronta, setAparenciaPronta] = useState(false);
  const pronto = (loaded || Boolean(error)) && aparenciaPronta;

  useEffect(() => {
    void restaurarAparencia().finally(() => setAparenciaPronta(true));
  }, []);

  useEffect(() => {
    if (pronto) void SplashScreen.hideAsync();
  }, [pronto]);

  if (!pronto) return null;

  return (
    <ThemeProvider
      value={{
        ...base,
        colors: {
          ...base.colors,
          primary: colors.action,
          background: colors.background,
          card: colors.surface,
          text: colors.text,
          border: colors.divider,
        },
      }}
    >
      <StatusBar style="auto" />
      <View style={{ flex: 1, alignItems: "center", backgroundColor: colors.surfaceMuted }}>
        <View style={{ flex: 1, width: "100%", maxWidth: sizes.columnMax }}>
          <ProvedorAutenticacao>
            <NavegacaoAutenticada />
          </ProvedorAutenticacao>
        </View>
      </View>
    </ThemeProvider>
  );
}

function NavegacaoAutenticada() {
  const { estado, erro, restaurarSessao } = useAutenticacao();
  const { colors, screenPadding, spacing } = useTheme();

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
        <ActivityIndicator size="large" color={colors.action} />
      </View>
    );
  }
  if (estado === "erro") {
    return (
      <View
        style={{
          flex: 1,
          justifyContent: "center",
          gap: spacing.md,
          padding: screenPadding,
          backgroundColor: colors.background,
        }}
      >
        <Texto variante="title1">Não consegui abrir sua sessão</Texto>
        <Texto tom="textSecondary">
          Sua despensa continua guardada. Confira a conexão e tente de novo.
        </Texto>
        <Aviso tom="danger" texto={erro} />
        <Botao titulo="Tentar de novo" onPress={() => void restaurarSessao()} />
      </View>
    );
  }

  const autenticado = estado === "autenticado";
  return (
    <Stack
      screenOptions={{
        headerShown: false,
        contentStyle: { backgroundColor: colors.background },
      }}
    >
      <Stack.Protected guard={autenticado} redirectTo="/login">
        <Stack.Screen name="(abas)" />
      </Stack.Protected>
      <Stack.Protected guard={!autenticado} redirectTo="/">
        <Stack.Screen name="login" />
        <Stack.Screen name="cadastro" />
      </Stack.Protected>
    </Stack>
  );
}
