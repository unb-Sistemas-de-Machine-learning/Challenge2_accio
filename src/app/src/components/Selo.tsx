import Feather from "@expo/vector-icons/Feather";
import { View } from "react-native";
import { useTheme } from "../theme";
import type { NomeDoIcone } from "./Botao";
import Texto from "./Texto";

export type TomDeStatus = "success" | "info" | "warning" | "danger";

export const ICONE_DO_STATUS: Record<TomDeStatus, NomeDoIcone> = {
  success: "check-circle",
  info: "info",
  warning: "alert-triangle",
  danger: "alert-circle",
};

export default function Selo({ tom, titulo }: { tom: TomDeStatus; titulo: string }) {
  const { colors, radii, sizes, spacing } = useTheme();

  return (
    <View
      style={{
        alignSelf: "flex-start",
        flexDirection: "row",
        alignItems: "center",
        gap: spacing.xxs,
        paddingHorizontal: spacing.xs,
        paddingVertical: spacing.xxs,
        borderRadius: radii.pill,
        backgroundColor: colors[tom].bg,
      }}
    >
      <Feather name={ICONE_DO_STATUS[tom]} size={sizes.iconSm} color={colors[tom].fg} />
      <Texto variante="label" style={{ color: colors[tom].fg }}>
        {titulo}
      </Texto>
    </View>
  );
}
