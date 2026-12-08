import { ActivityIndicator, View } from "react-native";
import { useTheme } from "../theme";
import Texto from "./Texto";

export default function Carregando({ texto }: { texto: string }) {
  const { colors, spacing } = useTheme();

  return (
    <View
      accessibilityLiveRegion="polite"
      style={{ flexDirection: "row", alignItems: "center", gap: spacing.xs }}
    >
      <ActivityIndicator color={colors.action} />
      <Texto variante="support" tom="textSecondary" style={{ flex: 1 }}>
        {texto}
      </Texto>
    </View>
  );
}
