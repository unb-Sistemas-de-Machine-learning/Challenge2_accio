import { useState } from "react";
import { TextInput, View, type TextInputProps } from "react-native";
import { textStyles, useTheme } from "../theme";
import Texto from "./Texto";

type Props = TextInputProps & { rotulo?: string };

export default function Campo({ rotulo, style, multiline, ...props }: Props) {
  const { colors, fontFamily, radii, sizes, spacing } = useTheme();
  const [focado, setFocado] = useState(false);

  return (
    <View style={{ gap: spacing.xxs }}>
      {rotulo ? <Texto variante="bodyStrong">{rotulo}</Texto> : null}
      <TextInput
        accessibilityLabel={rotulo}
        placeholderTextColor={colors.textSecondary}
        multiline={multiline}
        textAlignVertical={multiline ? "top" : "center"}
        {...props}
        onFocus={(evento) => {
          setFocado(true);
          props.onFocus?.(evento);
        }}
        onBlur={(evento) => {
          setFocado(false);
          props.onBlur?.(evento);
        }}
        style={[
          {
            minHeight: multiline ? sizes.inputHeight * 2 : sizes.inputHeight,
            paddingHorizontal: spacing.sm,
            paddingVertical: spacing.sm,
            borderWidth: sizes.hairline,
            borderRadius: radii.control,
            borderColor: focado ? colors.focus : colors.border,
            backgroundColor: colors.surface,
            color: colors.text,
            fontFamily: fontFamily.body,
            fontSize: textStyles.body.fontSize,
          },
          style,
        ]}
      />
    </View>
  );
}
