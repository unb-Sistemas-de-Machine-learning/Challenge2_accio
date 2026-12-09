import { router } from "expo-router";
import { Pressable } from "react-native";
import { SvgXml } from "react-native-svg";
import { MARCA } from "../ilustracoes/marca";
import { useTheme } from "../theme";
import Texto from "./Texto";

export default function BotaoDoMenu() {
  const { scheme, sizes, spacing } = useTheme();

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel="Voltar ao menu"
      onPress={() => router.navigate("/")}
      style={({ pressed }) => [
        {
          alignSelf: "flex-start",
          minHeight: sizes.touchTarget,
          flexDirection: "row",
          alignItems: "center",
          gap: spacing.xs,
        },
        pressed && { opacity: 0.7 },
      ]}
    >
      <SvgXml
        xml={scheme === "dark" ? MARCA.simboloEscuro : MARCA.simbolo}
        width={(sizes.iconLg * 93.8) / 101}
        height={sizes.iconLg}
      />
      <Texto variante="label" tom="textSecondary">
        Menu
      </Texto>
    </Pressable>
  );
}
