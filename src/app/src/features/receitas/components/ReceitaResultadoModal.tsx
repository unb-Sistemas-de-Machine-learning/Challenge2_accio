import { useState } from "react";
import {
  Linking,
  Modal,
  Pressable,
  ScrollView,
  Text,
  View,
} from "react-native";
import AppButton from "../../../components/AppButton";
import { colors } from "../../../theme/colors";
import type { ReceitaDaResposta } from "../types";

type Props = {
  receita: ReceitaDaResposta;
  mostrarNutricao: boolean;
  onFechar: () => void;
};

type Secao = "preparo" | "nutricao";

function valorNutricional(valor: number | null, unidade: string): string {
  if (valor === null) return "Não informado";
  return `${valor.toLocaleString("pt-BR", { maximumFractionDigits: 1 })} ${unidade}`;
}

export default function ReceitaResultadoModal({
  receita,
  mostrarNutricao,
  onFechar,
}: Props) {
  const [secao, setSecao] = useState<Secao | null>(null);
  const [erroLink, setErroLink] = useState("");
  const nutricional = receita.valores_nutricionais;
  const valores = [
    ["Calorias", valorNutricional(nutricional.calorias_kcal, "kcal")],
    ["Proteínas", valorNutricional(nutricional.proteinas_g, "g")],
    ["Carboidratos", valorNutricional(nutricional.carboidratos_g, "g")],
    ["Gorduras totais", valorNutricional(nutricional.gorduras_totais_g, "g")],
    [
      "Gorduras saturadas",
      valorNutricional(nutricional.gorduras_saturadas_g, "g"),
    ],
    ["Fibras", valorNutricional(nutricional.fibras_g, "g")],
    ["Açúcares", valorNutricional(nutricional.acucares_g, "g")],
    ["Sódio", valorNutricional(nutricional.sodio_mg, "mg")],
  ];

  async function abrirLink() {
    if (!receita.link) return;
    try {
      await Linking.openURL(receita.link);
      setErroLink("");
    } catch {
      setErroLink("Não foi possível abrir o link da receita.");
    }
  }

  return (
    <Modal
      visible
      transparent
      animationType="slide"
      onRequestClose={onFechar}
    >
      <View style={{ flex: 1, justifyContent: "center", padding: 16 }}>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Fechar receita"
          onPress={onFechar}
          style={{
            position: "absolute",
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            backgroundColor: colors.overlay,
          }}
        />
        <View
          style={{
            height: "85%",
            maxHeight: "90%",
            gap: 12,
            padding: 18,
            borderRadius: 14,
            backgroundColor: colors.surface,
          }}
        >
          <Text style={{ color: colors.text, fontSize: 20, fontWeight: "700" }}>
            {receita.titulo}
          </Text>

          <ScrollView
            style={{ flex: 1 }}
            contentContainerStyle={{ gap: 12 }}
          >
            <Text style={{ color: colors.text }}>{receita.descricao}</Text>
            {receita.link ? (
              <View style={{ gap: 4 }}>
                <Pressable
                  accessibilityRole="link"
                  accessibilityLabel="Abrir link da receita"
                  onPress={() => void abrirLink()}
                >
                  <Text selectable style={{ color: colors.primaryPressed }}>
                    {receita.link}
                  </Text>
                </Pressable>
                {erroLink ? (
                  <Text style={{ color: colors.danger }}>{erroLink}</Text>
                ) : null}
              </View>
            ) : null}
            <Text style={{ color: colors.muted }}>
              {receita.porcoes} porções · {receita.tempo_preparo_min} min de
              preparo
            </Text>

            <View style={{ gap: 6 }}>
              <Text style={{ color: colors.text, fontWeight: "700" }}>
                Ingredientes que você tem
              </Text>
              {receita.ingredientes_que_tenho.length ? (
                receita.ingredientes_que_tenho.map((ingrediente, indice) => (
                  <Text
                    key={`${ingrediente.nome}-${indice}`}
                    style={{ color: colors.text }}
                  >
                    • {ingrediente.nome} — {ingrediente.quantidade}
                  </Text>
                ))
              ) : (
                <Text style={{ color: colors.muted }}>Nenhum identificado.</Text>
              )}
            </View>

            <View style={{ gap: 6 }}>
              <Text style={{ color: colors.text, fontWeight: "700" }}>
                Ingredientes que faltam
              </Text>
              {receita.ingredientes_que_faltam.length ? (
                receita.ingredientes_que_faltam.map((ingrediente, indice) => (
                  <Text
                    key={`${ingrediente.nome}-${indice}`}
                    style={{ color: colors.text }}
                  >
                    • {ingrediente.nome} — {ingrediente.quantidade}
                  </Text>
                ))
              ) : (
                <Text style={{ color: colors.muted }}>
                  Você tem todos os ingredientes.
                </Text>
              )}
            </View>

            <View style={{ flexDirection: "row", gap: 8 }}>
              <Pressable
                accessibilityRole="button"
                accessibilityState={{ selected: secao === "preparo" }}
                onPress={() =>
                  setSecao(secao === "preparo" ? null : "preparo")
                }
                style={botaoSecaoStyle(secao === "preparo")}
              >
                <Text
                  style={{
                    color: colors.text,
                    fontWeight: "600",
                    textAlign: "center",
                  }}
                >
                  Modo de preparo
                </Text>
              </Pressable>
              {mostrarNutricao ? (
                <Pressable
                  accessibilityRole="button"
                  accessibilityState={{ selected: secao === "nutricao" }}
                  onPress={() =>
                    setSecao(secao === "nutricao" ? null : "nutricao")
                  }
                  style={botaoSecaoStyle(secao === "nutricao")}
                >
                  <Text
                    style={{
                      color: colors.text,
                      fontWeight: "600",
                      textAlign: "center",
                    }}
                  >
                    Valores nutricionais
                  </Text>
                </Pressable>
              ) : null}
            </View>

            {secao === "preparo" ? (
              <View style={{ gap: 8 }}>
                <Text style={{ color: colors.text, fontWeight: "700" }}>
                  Modo de preparo
                </Text>
                {receita.modo_preparo.map((etapa, indice) => (
                  <Text key={`${indice}-${etapa}`} style={{ color: colors.text }}>
                    {indice + 1}. {etapa}
                  </Text>
                ))}
              </View>
            ) : null}

            {mostrarNutricao && secao === "nutricao" ? (
              <View style={{ gap: 8 }}>
                <Text style={{ color: colors.text, fontWeight: "700" }}>
                  Valores por porção
                  {nutricional.estimada ? " (estimativas)" : ""}
                </Text>
                {valores.map(([nome, valor]) => (
                  <View
                    key={nome}
                    style={{
                      flexDirection: "row",
                      justifyContent: "space-between",
                      gap: 12,
                    }}
                  >
                    <Text style={{ color: colors.text }}>{nome}</Text>
                    <Text style={{ color: colors.text }}>{valor}</Text>
                  </View>
                ))}
                <Text style={{ color: colors.muted, fontSize: 12 }}>
                  Calorias e nutrientes são estimativas, em parte feitas por IA, e
                  podem errar. Não são aconselhamento nutricional.
                </Text>
              </View>
            ) : null}
          </ScrollView>

          <AppButton
            title="Fechar"
            variant="secondary"
            onPress={onFechar}
          />
        </View>
      </View>
    </Modal>
  );
}

function botaoSecaoStyle(selecionado: boolean) {
  return {
    minHeight: 44,
    flex: 1,
    justifyContent: "center" as const,
    alignItems: "center" as const,
    paddingHorizontal: 12,
    borderWidth: 1,
    borderRadius: 8,
    borderColor: selecionado ? colors.primary : colors.border,
    backgroundColor: selecionado ? colors.primarySoft : colors.surface,
  };
}
