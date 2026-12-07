import { Pressable, Text, View } from "react-native";
import { colors } from "../../../theme/colors";
import type { ReceitaDaResposta } from "../../receitas/types";
import type { Mensagem } from "../hooks/useChat";

type Props = {
  mensagem: Mensagem;
  onAbrirReceita: (
    receita: ReceitaDaResposta,
    mostrarNutricao: boolean,
  ) => void;
};

export default function ChatMensagem({ mensagem, onAbrirReceita }: Props) {
  const minha = mensagem.autor === "voce";

  return (
    <View
      style={{
        alignSelf: minha ? "flex-end" : "flex-start",
        maxWidth: "88%",
        gap: 8,
        padding: 12,
        borderRadius: 12,
        borderWidth: 1,
        borderColor: colors.border,
        backgroundColor: minha ? colors.primarySoft : colors.surface,
      }}
    >
      <Text selectable style={{ color: colors.text, lineHeight: 21 }}>
        {mensagem.texto}
      </Text>
      {mensagem.receitas.map((receita) => (
        <Pressable
          key={receita.id}
          accessibilityRole="button"
          accessibilityLabel={`Abrir receita ${receita.titulo}`}
          onPress={() => onAbrirReceita(receita, mensagem.mostrarNutricao)}
          style={{
            gap: 2,
            padding: 10,
            borderRadius: 8,
            borderWidth: 1,
            borderColor: colors.primary,
          }}
        >
          <Text style={{ color: colors.text, fontWeight: "700" }}>
            {receita.titulo}
          </Text>
          <Text style={{ color: colors.muted, fontSize: 12 }}>
            {receita.tempo_preparo_min} min · {receita.porcoes} porções
            {mensagem.mostrarNutricao &&
            receita.valores_nutricionais.calorias_kcal !== null
              ? ` · ${Math.round(receita.valores_nutricionais.calorias_kcal)} kcal (estimativa)`
              : ""}
          </Text>
        </Pressable>
      ))}
      {mensagem.mostrarNutricao ? (
        <Text style={{ color: colors.muted, fontSize: 12 }}>
          Calorias e nutrientes são estimativas, em parte feitas por IA, e podem
          errar. Não são aconselhamento nutricional.
        </Text>
      ) : null}
    </View>
  );
}
