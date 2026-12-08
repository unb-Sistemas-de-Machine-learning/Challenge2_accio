import { useEffect, useState } from "react";
import { Animated, Easing, View } from "react-native";
import Texto from "../../../components/Texto";
import { useReducaoDeMovimento } from "../../../hooks/useReducaoDeMovimento";
import { useTheme } from "../../../theme";
import PapelDaNota, { Tracejado } from "./PapelDaNota";

const LINHAS = ["80%", "55%", "70%", "45%"] as const;

export default function LendoNota() {
  const { colors, motion, radii, spacing } = useTheme();
  const reduzirMovimento = useReducaoDeMovimento();
  const [progresso] = useState(() => LINHAS.map(() => new Animated.Value(0)));

  useEffect(() => {
    if (reduzirMovimento) {
      progresso.forEach((valor) => valor.setValue(1));
      return;
    }
    const organizar = (destino: number) =>
      Animated.stagger(
        motion.duration.fast,
        progresso.map((valor) =>
          Animated.timing(valor, {
            toValue: destino,
            duration: motion.duration.slow,
            easing: Easing.bezier(...motion.easing.standard),
            useNativeDriver: true,
          }),
        ),
      );
    const ciclo = Animated.loop(
      Animated.sequence([organizar(1), Animated.delay(motion.duration.slow), organizar(0)]),
    );
    ciclo.start();
    return () => ciclo.stop();
  }, [motion, progresso, reduzirMovimento]);

  return (
    <View accessibilityLiveRegion="polite">
      <PapelDaNota>
        <Texto variante="bodyStrong">Estou lendo os itens da sua nota.</Texto>
        <Texto variante="support" tom="textSecondary">
          Pode levar um minuto.
        </Texto>
        <Tracejado />
        {LINHAS.map((largura, indice) => (
          <Animated.View
            key={largura}
            style={{
              width: largura,
              height: spacing.sm,
              borderRadius: radii.xs,
              backgroundColor: colors.surfaceMuted,
              opacity: progresso[indice].interpolate({
                inputRange: [0, 1],
                outputRange: [0.4, 1],
              }),
              transform: [
                {
                  translateX: progresso[indice].interpolate({
                    inputRange: [0, 1],
                    outputRange: [indice % 2 ? spacing.lg : spacing.md, 0],
                  }),
                },
              ],
            }}
          />
        ))}
      </PapelDaNota>
    </View>
  );
}
