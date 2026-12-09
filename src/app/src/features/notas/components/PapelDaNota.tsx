import type { ReactNode } from "react";
import { View } from "react-native";
import Picote from "../../../components/Picote";
import { useTheme } from "../../../theme";

export function Tracejado() {
  const { colors, sizes } = useTheme();

  return (
    <View style={{ height: sizes.hairline, overflow: "hidden" }}>
      <View
        style={{
          height: sizes.hairline * 2,
          borderWidth: sizes.hairline,
          borderStyle: "dashed",
          borderColor: colors.border,
        }}
      />
    </View>
  );
}

export default function PapelDaNota({ children }: { children: ReactNode }) {
  const { colors, spacing } = useTheme();

  return (
    <View>
      <Picote cor={colors.surface} posicao="topo" />
      <View style={{ gap: spacing.sm, padding: spacing.md, backgroundColor: colors.surface }}>
        {children}
      </View>
      <Picote cor={colors.surface} posicao="base" />
    </View>
  );
}
