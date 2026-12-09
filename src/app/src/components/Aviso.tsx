import Feather from "@expo/vector-icons/Feather";
import { Pressable, View } from "react-native";
import { useTheme } from "../theme";
import { ICONE_DO_STATUS, type TomDeStatus } from "./Selo";
import Texto from "./Texto";

export type Mensagem = {
  tom: TomDeStatus;
  texto: string;
  numeroDeLinhas?: number;
};

type Props = Mensagem & {
  // O título diz o que aconteceu; o texto, o que a pessoa pode fazer.
  titulo?: string;
  acao?: { titulo: string; onPress: () => void };
};

export default function Aviso({ tom, texto, numeroDeLinhas, titulo, acao }: Props) {
  const { colors, radii, sizes, spacing } = useTheme();
  const cor = colors[tom].fg;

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
      <Feather name={ICONE_DO_STATUS[tom]} size={sizes.icon} color={cor} />
      <View style={{ flex: 1, minWidth: 0, gap: spacing.xs }}>
        {titulo ? (
          <Texto variante="bodyStrong" style={{ color: cor }}>
            {titulo}
          </Texto>
        ) : null}
        <Texto
          selectable
          variante="support"
          numberOfLines={numeroDeLinhas}
          ellipsizeMode="tail"
          style={{ color: titulo ? colors.text : cor }}
        >
          {texto}
        </Texto>
        {acao ? (
          <Pressable
            accessibilityRole="button"
            onPress={acao.onPress}
            style={({ pressed }) => ({
              alignSelf: "flex-start",
              flexDirection: "row",
              alignItems: "center",
              gap: spacing.xs,
              marginTop: spacing.xs,
              paddingVertical: spacing.xs,
              paddingHorizontal: spacing.sm,
              borderRadius: radii.control,
              borderWidth: sizes.hairline,
              borderColor: cor,
              opacity: pressed ? 0.7 : 1,
            })}
          >
            <Feather name="rotate-cw" size={sizes.iconSm} color={cor} />
            <Texto variante="label" style={{ color: cor }}>
              {acao.titulo}
            </Texto>
          </Pressable>
        ) : null}
      </View>
    </View>
  );
}
