import { Pressable, View } from "react-native";
import Selo from "../../../components/Selo";
import Texto from "../../../components/Texto";
import { useTheme } from "../../../theme";
import type { ReceitaDaResposta } from "../types";
import { presencaDeIngredientes } from "../types";
import { textoDePorcoes, textoDeQuando } from "../../shared/formatar";

type Props = {
  receita: ReceitaDaResposta;
  mostrarNutricao: boolean;
  dataHora?: Date;
  onPress: () => void;
};

export default function CartaoDeReceita({ receita, mostrarNutricao, dataHora, onPress }: Props) {
  const quando = dataHora ? textoDeQuando(dataHora) : null;
  const { colors, elevation, radii, spacing } = useTheme();
  const presenca = presencaDeIngredientes(receita);
  const calorias = receita.valores_nutricionais.calorias_kcal;

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityHint="Abre a receita"
      onPress={onPress}
      style={({ pressed }) => [
        {
          gap: spacing.xxs,
          padding: spacing.md,
          borderRadius: radii.card,
          backgroundColor: colors.surface,
        },
        elevation.card,
        pressed && { opacity: 0.8 },
      ]}
    >
      <Texto variante="title2">{receita.titulo}</Texto>
      {presenca ? <Texto variante="support">{presenca}</Texto> : null}
      <Texto variante="support" tom="textSecondary">
        {receita.tempo_preparo_min} min · {textoDePorcoes(receita.porcoes)}
      </Texto>
      {mostrarNutricao && calorias !== null ? (
        <View style={{ flexDirection: "row", alignItems: "center", gap: spacing.xs }}>
          <Texto variante="receipt">{Math.round(calorias)} kcal por porção</Texto>
          <Selo tom="info" titulo="Estimado" />
        </View>
      ) : null}
      {quando ? (
        <Texto variante="support" tom="textSecondary">
          Iniciada {quando}
        </Texto>
      ) : null}
    </Pressable>
  );
}
