import { router, useFocusEffect, type Href } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { useCallback, useState } from "react";
import { Pressable, ScrollView, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import BotaoIcone from "../../components/BotaoIcone";
import Logotipo from "../../components/Logotipo";
import Picote from "../../components/Picote";
import Texto from "../../components/Texto";
import Ilustracao, { type NomeDoDesenho } from "../../ilustracoes/Ilustracao";
import Moldura, { type Tinta } from "../../ilustracoes/Moldura";
import { palette, useTheme } from "../../theme";
import { definirAparencia } from "../../theme/aparencia";

type Destino = {
  rota: Href;
  titulo: string;
  texto: string;
  desenho: NomeDoDesenho;
  tinta: Tinta;
};

const DESTINOS: Destino[] = [
  { rota: "/despensa", titulo: "Despensa", texto: "O que há em casa", desenho: "cenoura", tinta: "oliva" },
  { rota: "/receitas", titulo: "Receitas", texto: "O que cozinhar", desenho: "tomate", tinta: "tomate" },
  { rota: "./chat", titulo: "Chat", texto: "Pergunte à VIMA", desenho: "ovo", tinta: "mostarda" },
  { rota: "/perfil", titulo: "Perfil", texto: "Do seu jeito", desenho: "pao", tinta: "neutro" },
];

export default function MenuPage() {
  const { colors, elevation, radii, scheme, screenPadding, spacing } = useTheme();
  const insets = useSafeAreaInsets();
  const [focado, setFocado] = useState(false);
  const escuro = scheme === "dark";
  const cartao = [
    { gap: spacing.xs, padding: spacing.sm, borderRadius: radii.card, backgroundColor: colors.surface },
    elevation.card,
  ];

  useFocusEffect(
    useCallback(() => {
      setFocado(true);
      return () => setFocado(false);
    }, []),
  );

  return (
    <ScrollView
      bounces={false}
      style={{ backgroundColor: colors.background }}
      contentContainerStyle={{ paddingBottom: insets.bottom + spacing.lg }}
    >
      {focado ? <StatusBar style="light" /> : null}
      <View
        style={{
          alignItems: "center",
          gap: spacing.xs,
          paddingTop: insets.top + spacing.xs,
          paddingHorizontal: screenPadding,
          paddingBottom: spacing.lg,
          backgroundColor: palette.tomate[500],
        }}
      >
        <View style={{ alignSelf: "flex-end" }}>
          <BotaoIcone
            icone={escuro ? "sun" : "moon"}
            cor={palette.neutro[50]}
            accessibilityLabel={escuro ? "Usar modo claro" : "Usar modo escuro"}
            onPress={() => definirAparencia(escuro ? "light" : "dark")}
          />
        </View>
        <Logotipo largura={188} creme />
        <Texto variante="title1" style={{ color: palette.neutro[50], textAlign: "center" }}>
          Mais vida no seu dia.
        </Texto>
      </View>
      <Picote cor={palette.tomate[500]} posicao="base" />

      <View style={{ gap: spacing.sm, paddingHorizontal: screenPadding, paddingTop: spacing.md }}>
        <Texto variante="section">O que vamos fazer hoje?</Texto>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Enviar nota"
          onPress={() => router.navigate("./nota")}
          style={({ pressed }) => [cartao, pressed && { opacity: 0.8 }]}
        >
          <Moldura tinta="mostarda">
            <Ilustracao nome="notaComIngredientes" largura={208} />
          </Moldura>
          <Texto variante="title2">Enviar nota</Texto>
          <Texto variante="support" tom="textSecondary">
            Fotografe a compra e a despensa se atualiza depois que você conferir.
          </Texto>
        </Pressable>

        <View style={{ flexDirection: "row", flexWrap: "wrap", gap: spacing.sm }}>
          {DESTINOS.map((destino) => (
            <Pressable
              key={destino.titulo}
              accessibilityRole="button"
              accessibilityLabel={`${destino.titulo}: ${destino.texto}`}
              onPress={() => router.navigate(destino.rota)}
              style={({ pressed }) => [
                cartao,
                { flexBasis: "45%", flexGrow: 1 },
                pressed && { opacity: 0.8 },
              ]}
            >
              <Moldura tinta={destino.tinta}>
                <Ilustracao nome={destino.desenho} largura={72} />
              </Moldura>
              <Texto variante="title2">{destino.titulo}</Texto>
              <Texto variante="support" tom="textSecondary">
                {destino.texto}
              </Texto>
            </Pressable>
          ))}
        </View>
      </View>
    </ScrollView>
  );
}
