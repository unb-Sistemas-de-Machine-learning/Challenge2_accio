import type { ReactNode } from "react";
import { KeyboardAvoidingView, Modal, Platform, Pressable, StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useReducaoDeMovimento } from "../hooks/useReducaoDeMovimento";
import { useTheme } from "../theme";
import BotaoIcone from "./BotaoIcone";
import Texto from "./Texto";

type Props = {
  titulo: string;
  onFechar: () => void;
  children: ReactNode;
  bloqueada?: boolean;
  fecharAoTocarFora?: boolean;
};

export default function Folha({
  titulo,
  onFechar,
  children,
  bloqueada = false,
  fecharAoTocarFora = true,
}: Props) {
  const { colors, radii, screenPadding, sizes, spacing } = useTheme();
  const insets = useSafeAreaInsets();
  const reduzirMovimento = useReducaoDeMovimento();

  function fechar() {
    if (!bloqueada) onFechar();
  }

  return (
    <Modal
      visible
      transparent
      animationType={reduzirMovimento ? "none" : "slide"}
      onRequestClose={fechar}
    >
      <KeyboardAvoidingView
        behavior={Platform.OS === "ios" ? "padding" : undefined}
        style={{
          flex: 1,
          justifyContent: "flex-end",
          paddingTop: insets.top,
          backgroundColor: colors.overlay,
        }}
      >
        <Pressable
          accessible={false}
          onPress={fecharAoTocarFora ? fechar : undefined}
          style={StyleSheet.absoluteFill}
        />
        <View
          accessibilityViewIsModal
          style={{
            width: "100%",
            maxWidth: sizes.columnMax,
            alignSelf: "center",
            maxHeight: "94%",
            gap: spacing.md,
            paddingTop: spacing.md,
            paddingHorizontal: screenPadding,
            paddingBottom: insets.bottom + spacing.md,
            borderTopLeftRadius: radii.sheet,
            borderTopRightRadius: radii.sheet,
            backgroundColor: colors.background,
          }}
        >
          <View style={{ flexDirection: "row", alignItems: "center", gap: spacing.xs }}>
            <Texto accessibilityRole="header" variante="title2" style={{ flex: 1 }}>
              {titulo}
            </Texto>
            <BotaoIcone
              icone="x"
              accessibilityLabel="Fechar"
              desabilitado={bloqueada}
              onPress={onFechar}
            />
          </View>
          {children}
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
}
