import { Link } from "expo-router";
import FontAwesome from "@expo/vector-icons/FontAwesome";
import { Pressable, ScrollView, Text, View } from "react-native";
import { colors } from "../theme/colors";

const paginas = [
  {
    titulo: "Despensa",
    caminho: "/despensa",
    descricao: "Consulte e organize seus produtos",
    icone: "shopping-basket",
  },
  {
    titulo: "Notas",
    caminho: "/notas",
    descricao: "Fotografe ou anexe uma nota",
    icone: "camera",
  },
  {
    titulo: "Receitas",
    caminho: "/receitas",
    descricao: "Prepare uma busca de receitas",
    icone: "cutlery",
  },
  {
    titulo: "Perfil e preferências",
    caminho: "/perfil",
    descricao: "Configure suas preferências alimentares",
    icone: "user",
  },
] as const;

export default function Index() {
  return (
    <ScrollView contentContainerStyle={{ padding: 24, gap: 16 }}>
      <View
        style={{
          width: "100%",
          maxWidth: 760,
          alignSelf: "center",
          gap: 16,
        }}
      >
        <View style={{ gap: 6, marginBottom: 4 }}>
          <Text style={{ color: colors.text, fontSize: 26, fontWeight: "bold" }}>
            Gestor de Despensa
          </Text>
          <Text style={{ color: colors.muted }}>
            O que você gostaria de fazer?
          </Text>
        </View>

        <View
          style={{
            flexDirection: "row",
            flexWrap: "wrap",
            justifyContent: "space-between",
            gap: 12,
          }}
        >
          {paginas.map((pagina) => (
            <Link key={pagina.caminho} href={pagina.caminho} asChild>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel={pagina.titulo}
                style={{
                  width: "47%",
                  minHeight: 138,
                  justifyContent: "space-between",
                  borderWidth: 1,
                  borderColor: colors.border,
                  borderTopWidth: 4,
                  borderTopColor: colors.primary,
                  borderRadius: 12,
                  backgroundColor: colors.surface,
                  padding: 14,
                }}
              >
                <FontAwesome
                  name={pagina.icone}
                  size={22}
                  color={colors.primaryPressed}
                />
                <View style={{ gap: 4 }}>
                  <Text
                    style={{
                      color: colors.text,
                      fontSize: 16,
                      fontWeight: "700",
                    }}
                  >
                    {pagina.titulo}
                  </Text>
                  <Text style={{ color: colors.muted, fontSize: 12 }}>
                    {pagina.descricao}
                  </Text>
                </View>
              </Pressable>
            </Link>
          ))}
        </View>

      </View>
    </ScrollView>
  );
}