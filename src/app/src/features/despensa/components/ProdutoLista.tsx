import FontAwesome from "@expo/vector-icons/FontAwesome";
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  Text,
  View,
} from "react-native";
import AppButton from "../../../components/AppButton";
import { colors } from "../../../theme/colors";
import { Produto } from "../types";

type Props = {
  produtos: Produto[];
  carregando: boolean;
  excluindoId: number | null;
  erro: string;
  itemParaExcluir: Produto | null;
  onEditar: (produto: Produto) => void;
  onPedirExclusao: (produto: Produto) => void;
  onCancelarExclusao: () => void;
  onConfirmarExclusao: (produto: Produto) => void;
  onAtualizar: () => void;
};

export default function ProdutoLista({
  produtos,
  carregando,
  excluindoId,
  erro,
  itemParaExcluir,
  onEditar,
  onPedirExclusao,
  onCancelarExclusao,
  onConfirmarExclusao,
  onAtualizar,
}: Props) {
  if (carregando) {
    return <ActivityIndicator accessibilityLabel="Carregando produtos" />;
  }

  return (
    <>
      {erro ? <Text style={{ color: colors.danger }}>{erro}</Text> : null}
      {produtos.length === 0 && !erro ? (
        <Text>Nenhum produto na despensa.</Text>
      ) : null}
      {itemParaExcluir ? (
        <View
          style={{
            padding: 12,
            borderRadius: 8,
            borderWidth: 1,
            borderColor: colors.danger,
            backgroundColor: colors.dangerSoft,
            gap: 8,
          }}
        >
          <Text>Excluir {itemParaExcluir.nome} da despensa?</Text>
          <View style={{ gap: 8 }}>
            <AppButton
              title="Cancelar"
              onPress={onCancelarExclusao}
              variant="secondary"
              disabled={excluindoId !== null}
            />
            <AppButton
              title={
                excluindoId === itemParaExcluir.id
                  ? "Excluindo..."
                  : "Confirmar exclusão"
              }
              onPress={() => onConfirmarExclusao(itemParaExcluir)}
              disabled={excluindoId === itemParaExcluir.id}
              variant="danger"
            />
          </View>
        </View>
      ) : null}
      <ScrollView>
        <View style={{ gap: 10 }}>
          {produtos.map((produto) => (
            <View
              key={produto.id}
              style={{
                flexDirection: "row",
                alignItems: "center",
                justifyContent: "space-between",
                borderBottomWidth: 1,
                borderBottomColor: colors.border,
                paddingVertical: 10,
                gap: 10,
              }}
            >
              <View style={{ flex: 1 }}>
                <Text style={{ color: colors.text, fontWeight: "bold" }}>
                  {produto.nome}
                </Text>
                <Text style={{ color: colors.muted }}>
                  {produto.quantidade} {produto.unidade}
                </Text>
              </View>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel={`Editar ${produto.nome}`}
                onPress={() => onEditar(produto)}
                style={{ padding: 8 }}
              >
                <FontAwesome name="pencil" size={18} color={colors.text} />
              </Pressable>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel={`Excluir ${produto.nome}`}
                disabled={excluindoId === produto.id}
                onPress={() => onPedirExclusao(produto)}
                style={{ padding: 8 }}
              >
                {excluindoId === produto.id ? (
                  <ActivityIndicator size="small" />
                ) : (
                  <FontAwesome name="trash" size={18} color={colors.danger} />
                )}
              </Pressable>
            </View>
          ))}
        </View>
      </ScrollView>
    </>
  );
}
