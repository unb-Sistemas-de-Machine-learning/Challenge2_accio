import { ScrollView, Text, TextInput, View } from "react-native";
import AppButton from "../../../components/AppButton";
import { colors } from "../../../theme/colors";
import { PedidoDePerfil } from "../hooks/usePerfilPedido";

type Props = {
  aversoesAlergias: string;
  setAversoesAlergias: (valor: string) => void;
  preferencias: string;
  setPreferencias: (valor: string) => void;
  pedido: PedidoDePerfil | null;
  onPrepararPedido: () => void;
};

export default function PerfilForm({
  aversoesAlergias,
  setAversoesAlergias,
  preferencias,
  setPreferencias,
  pedido,
  onPrepararPedido,
}: Props) {
  return (
    <ScrollView contentContainerStyle={{ padding: 20, gap: 14 }}>
      <Text style={{ color: colors.text, fontSize: 22, fontWeight: "bold" }}>Perfil</Text>
      <Text style={{ color: colors.muted }}>
        Informe alergias, alimentos que evita e preferências para orientar futuras
        sugestões de receitas. Separe os itens por vírgula.
      </Text>

      <View style={{ gap: 6 }}>
        <Text style={{ color: colors.text, fontWeight: "bold" }}>Aversões e alergias</Text>
        <TextInput
          value={aversoesAlergias}
          onChangeText={setAversoesAlergias}
          placeholder="Ex.: amendoim, camarão, coentro"
          placeholderTextColor={colors.muted}
          accessibilityLabel="Aversões e alergias, separadas por vírgula"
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
        <Text style={{ color: colors.text, fontWeight: "bold" }}>Preferências</Text>
        <TextInput
          value={preferencias}
          onChangeText={setPreferencias}
          placeholder="Ex.: vegetariano, comida apimentada, baixo custo"
          placeholderTextColor={colors.muted}
          accessibilityLabel="Preferências alimentares, separadas por vírgula"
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

      <AppButton title="Preparar requisição" onPress={onPrepararPedido} />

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
            O envio será conectado quando o endpoint de perfil estiver disponível:
          </Text>
          <Text selectable style={{ color: colors.text, fontFamily: "monospace" }}>
            {JSON.stringify(pedido, null, 2)}
          </Text>
        </View>
      ) : null}
    </ScrollView>
  );
}
