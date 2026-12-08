import { View } from "react-native";
import Texto from "../../../components/Texto";
import { useTheme } from "../../../theme";
import CartaoDeReceita from "../../receitas/components/CartaoDeReceita";
import type { ReceitaDaResposta } from "../../receitas/types";
import type { Mensagem } from "../hooks/useChat";

type Props = {
  mensagem: Mensagem;
  onAbrirReceita: (receita: ReceitaDaResposta, mostrarNutricao: boolean) => void;
};

export default function ChatMensagem({ mensagem, onAbrirReceita }: Props) {
  const { colors, radii, sizes, spacing } = useTheme();
  const minha = mensagem.autor === "voce";

  return (
    <View style={{ gap: spacing.xs }}>
      <View
        accessibilityLabel={`${minha ? "Você" : "VIMA"}: ${mensagem.texto}`}
        style={{
          alignSelf: minha ? "flex-end" : "flex-start",
          maxWidth: "88%",
          padding: spacing.sm,
          borderRadius: radii.card,
          borderWidth: sizes.hairline,
          borderColor: colors.divider,
          backgroundColor: minha ? colors.surfaceMuted : colors.surface,
        }}
      >
        <Texto selectable>{mensagem.texto}</Texto>
      </View>
      {mensagem.receitas.map((receita) => (
        <CartaoDeReceita
          key={receita.id}
          receita={receita}
          mostrarNutricao={mensagem.mostrarNutricao}
          onPress={() => onAbrirReceita(receita, mensagem.mostrarNutricao)}
        />
      ))}
      {mensagem.mostrarNutricao ? (
        <Texto variante="support" tom="textSecondary">
          Calorias e nutrientes são estimativas, em parte feitas por IA, e podem errar. Não são
          aconselhamento nutricional.
        </Texto>
      ) : null}
    </View>
  );
}
