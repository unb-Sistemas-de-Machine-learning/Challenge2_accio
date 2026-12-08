import Feather from "@expo/vector-icons/Feather";
import { Tabs } from "expo-router/js-tabs";
import { View } from "react-native";
import type { NomeDoIcone } from "../../components/Botao";
import Texto from "../../components/Texto";
import { useTheme } from "../../theme";

const ALTURA_DO_ICONE = 28;

const ABAS: { rota: string; titulo: string; icone: NomeDoIcone; destaque?: boolean }[] = [
  { rota: "despensa", titulo: "Despensa", icone: "archive" },
  { rota: "receitas", titulo: "Receitas", icone: "book-open" },
  { rota: "nota", titulo: "Nota", icone: "camera", destaque: true },
  { rota: "chat", titulo: "Chat", icone: "message-circle" },
  { rota: "perfil", titulo: "Perfil", icone: "user" },
];

export default function AbasLayout() {
  const { colors, fontFamily, radii, sizes } = useTheme();

  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarHideOnKeyboard: true,
        tabBarActiveTintColor: colors.action,
        tabBarInactiveTintColor: colors.textSecondary,
        tabBarStyle: { backgroundColor: colors.surface, borderTopColor: colors.divider },
        sceneStyle: { backgroundColor: colors.background },
      }}
    >
      <Tabs.Screen name="index" options={{ href: null, tabBarStyle: { display: "none" } }} />
      {ABAS.map((aba) => (
        <Tabs.Screen
          key={aba.rota}
          name={aba.rota}
          options={{
            title: aba.titulo,
            tabBarIcon: ({ focused }) =>
              aba.destaque ? (
                <View
                  style={{
                    width: ALTURA_DO_ICONE,
                    height: ALTURA_DO_ICONE,
                    alignItems: "center",
                    justifyContent: "center",
                    borderRadius: radii.pill,
                    backgroundColor: colors.action,
                  }}
                >
                  <Feather name={aba.icone} size={sizes.iconSm} color={colors.onAction} />
                </View>
              ) : (
                <Feather
                  name={aba.icone}
                  size={sizes.iconLg}
                  color={focused ? colors.action : colors.textSecondary}
                />
              ),
            tabBarLabel: ({ focused, color }) => (
              <Texto
                variante="label"
                style={{
                  color,
                  textTransform: "none",
                  fontFamily: focused ? fontFamily.bodyBold : fontFamily.bodyMedium,
                }}
              >
                {aba.titulo}
              </Texto>
            ),
          }}
        />
      ))}
    </Tabs>
  );
}
