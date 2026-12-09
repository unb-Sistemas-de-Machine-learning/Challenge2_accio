import { Text, type TextProps } from "react-native";
import { textStyles, useTheme, type TextVariant } from "../theme";

type Props = TextProps & {
  variante?: TextVariant;
  tom?: "text" | "textSecondary" | "link" | "onAction";
};

export default function Texto({
  variante = "body",
  tom = "text",
  style,
  ...props
}: Props) {
  const { colors } = useTheme();
  const titulo = variante === "display" || variante === "title1";

  return (
    <Text
      accessibilityRole={titulo ? "header" : undefined}
      {...props}
      style={[textStyles[variante], { color: colors[tom] }, style]}
    />
  );
}
