import type { ReactElement, ReactNode } from "react";
import { ScrollView, View, type RefreshControlProps } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Ilustracao, { type NomeDoDesenho } from "../ilustracoes/Ilustracao";
import Moldura, { type Tinta } from "../ilustracoes/Moldura";
import { useTheme } from "../theme";
import BotaoDoMenu from "./BotaoDoMenu";
import Texto from "./Texto";

type Props = {
  titulo: string;
  apoio?: string;
  desenho: NomeDoDesenho;
  tinta: Tinta;
  children: ReactNode;
  atualizacao?: ReactElement<RefreshControlProps>;
};

export default function Tela({ titulo, apoio, desenho, tinta, children, atualizacao }: Props) {
  const { colors, screenPadding, spacing } = useTheme();
  const insets = useSafeAreaInsets();

  return (
    <View style={{ flex: 1, paddingTop: insets.top, backgroundColor: colors.background }}>
      <ScrollView
        automaticallyAdjustKeyboardInsets
        keyboardShouldPersistTaps="handled"
        refreshControl={atualizacao}
        contentContainerStyle={{
          gap: spacing.md,
          paddingHorizontal: screenPadding,
          paddingTop: spacing.xs,
          paddingBottom: spacing.xl,
        }}
      >
        <BotaoDoMenu />
        <View style={{ flexDirection: "row", alignItems: "center", gap: spacing.sm }}>
          <View style={{ flex: 1, gap: spacing.xxs }}>
            <Texto variante="title1">{titulo}</Texto>
            {apoio ? (
              <Texto variante="support" tom="textSecondary">
                {apoio}
              </Texto>
            ) : null}
          </View>
          <Moldura tinta={tinta}>
            <Ilustracao nome={desenho} largura={72} />
          </Moldura>
        </View>
        {children}
      </ScrollView>
    </View>
  );
}
