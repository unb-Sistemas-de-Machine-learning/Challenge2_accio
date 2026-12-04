import { Pressable, ScrollView, Text, TextInput, View } from "react-native";
import AppButton from "../../../components/AppButton";
import { colors } from "../../../theme/colors";
import { DIFICULDADES, Dificuldade, PedidoDeReceitas } from "../types";

type Props = {
  produtos: string;
  setProdutos: (valor: string) => void;
  dificuldade: Dificuldade;
  setDificuldade: (valor: Dificuldade) => void;
  tempoPreparo: string;
  setTempoPreparo: (valor: string) => void;
  quantidadePratos: string;
  setQuantidadePratos: (valor: string) => void;
  criteriosNutricionais: string;
  setCriteriosNutricionais: (valor: string) => void;
  orientacoesAdicionais: string;
  setOrientacoesAdicionais: (valor: string) => void;
  erro: string;
  pedido: PedidoDeReceitas | null;
  onPrepararPedido: () => void;
};

export default function ReceitasForm({
  produtos,
  setProdutos,
  dificuldade,
  setDificuldade,
  tempoPreparo,
  setTempoPreparo,
  quantidadePratos,
  setQuantidadePratos,
  criteriosNutricionais,
  setCriteriosNutricionais,
  orientacoesAdicionais,
  setOrientacoesAdicionais,
  erro,
  pedido,
  onPrepararPedido,
}: Props) {
  return (
    <ScrollView contentContainerStyle={{ padding: 20, gap: 14 }}>
      <Text style={{ color: colors.text, fontSize: 22, fontWeight: "bold" }}>Pedir uma receita</Text>
      <Text style={{ color: colors.muted }}>
        Informe o que gostaria de usar e as orientações que o agente deve considerar.
      </Text>

      <View style={{ gap: 6 }}>
        <Text style={{ color: colors.text, fontWeight: "bold" }}>Produtos preferidos</Text>
        <TextInput
          value={produtos}
          onChangeText={setProdutos}
          placeholder="Ex.: arroz, ovos, tomate"
          placeholderTextColor={colors.muted}
          accessibilityLabel="Produtos preferidos separados por vírgula"
          style={{
            borderWidth: 1,
            borderColor: colors.border,
            padding: 12,
            borderRadius: 8,
            color: colors.text,
            backgroundColor: colors.surface,
          }}
        />
      </View>

      <View style={{ gap: 8 }}>
        <Text style={{ color: colors.text, fontWeight: "bold" }}>Dificuldade</Text>
        <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>
          {DIFICULDADES.map((opcao) => (
            <Pressable
              key={opcao.valor}
              accessibilityRole="button"
              accessibilityState={{ selected: dificuldade === opcao.valor }}
              onPress={() => setDificuldade(opcao.valor)}
              style={{
                borderWidth: 1,
                borderColor:
                  dificuldade === opcao.valor ? colors.primary : colors.border,
                borderRadius: 8,
                paddingHorizontal: 12,
                paddingVertical: 8,
                backgroundColor:
                  dificuldade === opcao.valor ? colors.primarySoft : colors.surface,
              }}
            >
              <Text style={{ color: colors.text }}>{opcao.titulo}</Text>
            </Pressable>
          ))}
        </View>
      </View>

      <View style={{ gap: 6 }}>
        <Text style={{ color: colors.text, fontWeight: "bold" }}>Tempo máximo de preparo (minutos)</Text>
        <TextInput
          value={tempoPreparo}
          onChangeText={setTempoPreparo}
          keyboardType="number-pad"
          placeholderTextColor={colors.muted}
          accessibilityLabel="Tempo máximo de preparo em minutos"
          style={{
            borderWidth: 1,
            borderColor: colors.border,
            padding: 12,
            borderRadius: 8,
            color: colors.text,
            backgroundColor: colors.surface,
          }}
        />
      </View>

      <View style={{ gap: 6 }}>
        <Text style={{ color: colors.text, fontWeight: "bold" }}>Quantidade de pratos</Text>
        <TextInput
          value={quantidadePratos}
          onChangeText={setQuantidadePratos}
          keyboardType="number-pad"
          placeholderTextColor={colors.muted}
          accessibilityLabel="Quantidade de pratos"
          style={{
            borderWidth: 1,
            borderColor: colors.border,
            padding: 12,
            borderRadius: 8,
            color: colors.text,
            backgroundColor: colors.surface,
          }}
        />
      </View>

      <View style={{ gap: 6 }}>
        <Text style={{ color: colors.text, fontWeight: "bold" }}>
          Critérios nutricionais (opcional)
        </Text>
        <TextInput
          value={criteriosNutricionais}
          onChangeText={setCriteriosNutricionais}
          placeholder="Ex.: até 500 kcal por porção, mais proteína, pouco açúcar"
          placeholderTextColor={colors.muted}
          accessibilityLabel="Critérios nutricionais para a receita"
          multiline
          textAlignVertical="top"
          style={{
            minHeight: 96,
            borderWidth: 1,
            borderColor: colors.border,
            padding: 12,
            borderRadius: 8,
            color: colors.text,
            backgroundColor: colors.surface,
          }}
        />
      </View>

      <View style={{ gap: 6 }}>
        <Text style={{ color: colors.text, fontWeight: "bold" }}>
          Outras orientações (opcional)
        </Text>
        <TextInput
          value={orientacoesAdicionais}
          onChangeText={setOrientacoesAdicionais}
          placeholder="Ex.: sem forno, econômico, evite coentro"
          placeholderTextColor={colors.muted}
          accessibilityLabel="Outras orientações para a receita"
          multiline
          textAlignVertical="top"
          style={{
            minHeight: 96,
            borderWidth: 1,
            borderColor: colors.border,
            padding: 12,
            borderRadius: 8,
            color: colors.text,
            backgroundColor: colors.surface,
          }}
        />
      </View>

      {erro ? <Text style={{ color: colors.danger }}>{erro}</Text> : null}
      <AppButton
        title="Preparar pedido para o agente"
        onPress={onPrepararPedido}
      />

      {pedido ? (
        <View
          style={{
            gap: 8,
            padding: 12,
            backgroundColor: colors.primarySoft,
            borderRadius: 8,
          }}
        >
          <Text style={{ color: colors.text, fontWeight: "bold" }}>Requisição preparada</Text>
          <Text style={{ color: colors.text }}>
            A integração com o agente ainda não está conectada. Este objeto reúne
            os filtros e as orientações para enviar junto ao pedido:
          </Text>
          <Text selectable style={{ color: colors.text, fontFamily: "monospace" }}>
            {JSON.stringify(pedido, null, 2)}
          </Text>
        </View>
      ) : null}
    </ScrollView>
  );
}
