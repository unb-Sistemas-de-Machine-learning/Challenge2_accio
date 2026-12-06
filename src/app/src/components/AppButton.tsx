import { Pressable, Text } from "react-native";
import { colors } from "../theme/colors";

type Props = {
  title: string;
  onPress: () => void;
  disabled?: boolean;
  variant?: "primary" | "secondary" | "danger";
  accessibilityLabel?: string;
};

const VARIANT_STYLES = {
  primary: {
    backgroundColor: colors.primary,
    borderColor: colors.primary,
    textColor: colors.text,
  },
  secondary: {
    backgroundColor: colors.surface,
    borderColor: colors.border,
    textColor: colors.text,
  },
  danger: {
    backgroundColor: colors.dangerSoft,
    borderColor: colors.danger,
    textColor: colors.danger,
  },
} as const;

export default function AppButton({
  title,
  onPress,
  disabled = false,
  variant = "primary",
  accessibilityLabel,
}: Props) {
  const style = VARIANT_STYLES[variant];

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel ?? title}
      accessibilityState={{ disabled }}
      disabled={disabled}
      onPress={onPress}
      style={({ pressed }) => [
        {
          minHeight: 48,
          justifyContent: "center",
          alignItems: "center",
          paddingHorizontal: 16,
          paddingVertical: 11,
          borderWidth: 1,
          borderRadius: 10,
          backgroundColor: style.backgroundColor,
          borderColor: style.borderColor,
        },
        pressed && !disabled && { opacity: 0.82 },
        disabled && { opacity: 0.55 },
      ]}
    >
      <Text style={{ color: style.textColor, fontSize: 15, fontWeight: "600" }}>
        {title}
      </Text>
    </Pressable>
  );
}
