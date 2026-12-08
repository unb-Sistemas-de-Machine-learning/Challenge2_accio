import type { ReactNode } from "react";
import { View, type StyleProp, type ViewStyle } from "react-native";
import { palette, useTheme } from "../theme";

const TINTAS = {
  tomate: palette.tomate[50],
  mostarda: palette.mostarda[50],
  oliva: palette.oliva[100],
  neutro: palette.neutro[100],
};

export type Tinta = keyof typeof TINTAS;

type Props = { tinta: Tinta; children: ReactNode; style?: StyleProp<ViewStyle> };

export default function Moldura({ tinta, children, style }: Props) {
  const { colors, radii, scheme, spacing } = useTheme();

  return (
    <View
      style={[
        {
          alignItems: "center",
          justifyContent: "center",
          padding: spacing.xs,
          borderRadius: radii.card,
          backgroundColor: scheme === "dark" ? colors.surfaceMuted : TINTAS[tinta],
        },
        style,
      ]}
    >
      {children}
    </View>
  );
}
