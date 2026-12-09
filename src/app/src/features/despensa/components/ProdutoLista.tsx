import Feather from "@expo/vector-icons/Feather";
import { Pressable, View } from "react-native";
import BotaoIcone from "../../../components/BotaoIcone";
import Texto from "../../../components/Texto";
import Ilustracao from "../../../ilustracoes/Ilustracao";
import Moldura from "../../../ilustracoes/Moldura";
import { useTheme } from "../../../theme";
import { desenhoDoItem } from "../desenhoDoItem";
import { formatarQuantidade, Produto } from "../types";

type Props = {
  produtos: Produto[];
  onEditar: (produto: Produto) => void;
  onPedirExclusao: (produto: Produto) => void;
};

export default function ProdutoLista({ produtos, onEditar, onPedirExclusao }: Props) {
  const { colors, sizes, spacing } = useTheme();
  const ordenados = [...produtos].sort((a, b) => a.nome.localeCompare(b.nome, "pt-BR"));

  return (
    <View>
      {ordenados.map((produto) => {
        const arte = desenhoDoItem(produto.nome);
        return (
          <View
            key={produto.id}
            style={{
              flexDirection: "row",
              alignItems: "center",
              gap: spacing.xs,
              borderBottomWidth: sizes.hairline,
              borderBottomColor: colors.divider,
            }}
          >
            <Moldura tinta={arte?.tinta ?? "neutro"}>
              {arte ? (
                <Ilustracao nome={arte.desenho} largura={sizes.touchTarget - spacing.xs} />
              ) : (
                <View
                  style={{
                    width: sizes.touchTarget - spacing.xs,
                    height: sizes.touchTarget - spacing.xs,
                    alignItems: "center",
                    justifyContent: "center",
                  }}
                >
                  <Feather name="package" size={sizes.icon} color={colors.textSecondary} />
                </View>
              )}
            </Moldura>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel={`Editar ${produto.nome}, ${formatarQuantidade(produto.quantidade, produto.unidade)}`}
              onPress={() => onEditar(produto)}
              style={({ pressed }) => [
                { flex: 1, paddingVertical: spacing.sm },
                pressed && { opacity: 0.7 },
              ]}
            >
              <Texto numberOfLines={2} ellipsizeMode="tail">
                {produto.nome}
              </Texto>
              <Texto variante="receipt" tom="textSecondary">
                {formatarQuantidade(produto.quantidade, produto.unidade)}
              </Texto>
            </Pressable>
            <BotaoIcone
              icone="trash-2"
              accessibilityLabel={`Excluir ${produto.nome}`}
              onPress={() => onPedirExclusao(produto)}
            />
          </View>
        );
      })}
    </View>
  );
}
