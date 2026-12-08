import Feather from "@expo/vector-icons/Feather";
import { Pressable } from "react-native";
import { useTheme } from "../theme";
import Texto from "./Texto";

type Props = {
  titulo: string;
  onPress: () => void;
  selecionado?: boolean;
  desabilitado?: boolean;
  accessibilityLabel?: string;
};

export default function Chip({
  titulo,
  onPress,
  selecionado,
  desabilitado = false,
  accessibilityLabel,
}: Props) {
  const { colors, radii, sizes, spacing } = useTheme();

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel ?? titulo}
      accessibilityState={{ selected: selecionado, disabled: desabilitado }}
      disabled={desabilitado}
      onPress={onPress}
      style={({ pressed }) => [
        {
          minHeight: sizes.touchTarget,
          flexDirection: "row",
          alignItems: "center",
          gap: spacing.xxs,
          paddingHorizontal: spacing.md,
          borderRadius: radii.pill,
          borderWidth: sizes.hairline,
          borderColor: selecionado ? colors.action : colors.border,
          backgroundColor: selecionado ? colors.surfaceMuted : colors.surface,
        },
        pressed && { opacity: 0.7 },
      ]}
    >
      {selecionado ? (
        <Feather name="check" size={sizes.iconSm} color={colors.action} />
      ) : null}
      <Texto variante="support">{titulo}</Texto>
    </Pressable>
  );
}
