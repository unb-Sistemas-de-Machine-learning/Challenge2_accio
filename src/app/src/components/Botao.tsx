import Feather from "@expo/vector-icons/Feather";
import { useState, type ComponentProps } from "react";
import { ActivityIndicator, Pressable } from "react-native";
import { useTheme } from "../theme";
import Texto from "./Texto";

export type NomeDoIcone = ComponentProps<typeof Feather>["name"];

type Props = {
  titulo: string;
  onPress: () => void;
  variante?: "primario" | "secundario" | "terciario" | "perigo";
  icone?: NomeDoIcone;
  desabilitado?: boolean;
  carregando?: boolean;
  accessibilityLabel?: string;
};

export default function Botao({
  titulo,
  onPress,
  variante = "primario",
  icone,
  desabilitado = false,
  carregando = false,
  accessibilityLabel,
}: Props) {
  const { colors, radii, sizes, spacing } = useTheme();
  const [focado, setFocado] = useState(false);
  const inativo = desabilitado || carregando;
  const estilo = {
    primario: { fundo: colors.action, borda: colors.action, texto: colors.onAction },
    secundario: { fundo: colors.surface, borda: colors.border, texto: colors.text },
    terciario: { fundo: "transparent", borda: "transparent", texto: colors.link },
    perigo: { fundo: colors.danger.bg, borda: colors.danger.fg, texto: colors.danger.fg },
  }[variante];

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel ?? titulo}
      accessibilityState={{ disabled: inativo, busy: carregando }}
      disabled={inativo}
      onPress={onPress}
      onFocus={() => setFocado(true)}
      onBlur={() => setFocado(false)}
      style={({ pressed }) => [
        {
          minHeight: sizes.buttonHeight,
          flexDirection: "row",
          justifyContent: "center",
          alignItems: "center",
          gap: spacing.xs,
          paddingHorizontal: spacing.md,
          paddingVertical: spacing.sm,
          borderRadius: radii.control,
          borderWidth: sizes.hairline,
          borderColor: focado ? colors.focus : estilo.borda,
          backgroundColor:
            pressed && variante === "primario" ? colors.actionPressed : estilo.fundo,
        },
        pressed && variante !== "primario" && { opacity: 0.7 },
        desabilitado && { opacity: 0.5 },
      ]}
    >
      {carregando ? (
        <ActivityIndicator color={estilo.texto} />
      ) : icone ? (
        <Feather name={icone} size={sizes.icon} color={estilo.texto} />
      ) : null}
      <Texto variante="button" style={{ color: estilo.texto, flexShrink: 1, textAlign: "center" }}>
        {titulo}
      </Texto>
    </Pressable>
  );
}
