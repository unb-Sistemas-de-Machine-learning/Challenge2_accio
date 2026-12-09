import Feather from "@expo/vector-icons/Feather";
import { View } from "react-native";
import { useTheme } from "../theme";
import { ICONE_DO_STATUS, type TomDeStatus } from "./Selo";
import Texto from "./Texto";

export type Mensagem = {
  tom: TomDeStatus;
  texto: string;
  numeroDeLinhas?: number;
};

export default function Aviso({ tom, texto, numeroDeLinhas }: Mensagem) {
  const { colors, radii, sizes, spacing } = useTheme();

  return (
    <View
      accessibilityRole={tom === "danger" ? "alert" : undefined}
      accessibilityLiveRegion="polite"
      style={{
        flexDirection: "row",
        gap: spacing.xs,
        padding: spacing.sm,
        borderRadius: radii.control,
        backgroundColor: colors[tom].bg,
      }}
    >
      <Feather name={ICONE_DO_STATUS[tom]} size={sizes.icon} color={colors[tom].fg} />
      <Texto
        selectable
        variante="support"
        numberOfLines={numeroDeLinhas}
        ellipsizeMode="tail"
        style={{ flex: 1, minWidth: 0, color: colors[tom].fg }}
      >
        {texto}
      </Texto>
    </View>
  );
}
