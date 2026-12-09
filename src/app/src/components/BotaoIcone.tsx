import Feather from "@expo/vector-icons/Feather";
import { Pressable } from "react-native";
import { useTheme } from "../theme";
import type { NomeDoIcone } from "./Botao";

type Props = {
  icone: NomeDoIcone;
  accessibilityLabel: string;
  onPress: () => void;
  desabilitado?: boolean;
  destaque?: boolean;
  cor?: string;
};

export default function BotaoIcone({
  icone,
  accessibilityLabel,
  onPress,
  desabilitado = false,
  destaque = false,
  cor,
}: Props) {
  const { colors, radii, sizes } = useTheme();

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel}
      accessibilityState={{ disabled: desabilitado }}
      disabled={desabilitado}
      onPress={onPress}
      style={({ pressed }) => [
        {
          minWidth: sizes.touchTarget,
          minHeight: sizes.touchTarget,
          justifyContent: "center",
          alignItems: "center",
          borderRadius: radii.control,
          backgroundColor: destaque ? colors.action : "transparent",
        },
        pressed && { opacity: 0.7 },
        desabilitado && { opacity: 0.5 },
      ]}
    >
      <Feather
        name={icone}
        size={sizes.icon}
        color={cor ?? (destaque ? colors.onAction : colors.text)}
      />
    </Pressable>
  );
}
