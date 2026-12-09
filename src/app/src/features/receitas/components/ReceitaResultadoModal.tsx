import Feather from "@expo/vector-icons/Feather";
import { useState } from "react";
import { Linking, ScrollView, View } from "react-native";
import Aviso from "../../../components/Aviso";
import Botao from "../../../components/Botao";
import Chip from "../../../components/Chip";
import Folha from "../../../components/Folha";
import Selo from "../../../components/Selo";
import Texto from "../../../components/Texto";
import { useTheme } from "../../../theme";
import { presencaDeIngredientes } from "../types";
import type { ReceitaDaResposta } from "../types";
import AvisoDeCuidado from "./AvisoDeCuidado";
import { textoDePorcoes } from "../../shared/formatar";

type Props = {
  receita: ReceitaDaResposta;
  mostrarNutricao: boolean;
  onFechar: () => void;
  onFazer: () => void;
  fazendo?: boolean;
  erroAoFazer?: string;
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
  onFazer,
  fazendo = false,
  erroAoFazer = "",
}: Props) {
  const { colors, sizes, spacing } = useTheme();
  const [secao, setSecao] = useState<Secao | null>(null);
  const [erroLink, setErroLink] = useState("");
  const nutricional = receita.valores_nutricionais;
  const presenca = presencaDeIngredientes(receita);
  const ingredientes = [
    ...receita.ingredientes_que_tenho.map((item) => ({ ...item, tem: true })),
    ...receita.ingredientes_que_faltam.map((item) => ({ ...item, tem: false })),
  ];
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
    <Folha titulo={receita.titulo} onFechar={onFechar}>
      <ScrollView contentContainerStyle={{ gap: spacing.md }}>
        <Texto>{receita.descricao}</Texto>
        <Texto variante="support" tom="textSecondary">
          {textoDePorcoes(receita.porcoes)} · {receita.tempo_preparo_min} min de preparo
        </Texto>

        <View style={{ gap: spacing.xxs }}>
          <Texto variante="section">{presenca ?? "Ingredientes"}</Texto>
          {ingredientes.map((ingrediente, indice) => (
            <View
              key={`${ingrediente.nome}-${indice}`}
              style={{
                flexDirection: "row",
                alignItems: "flex-start",
                gap: spacing.xs,
                paddingVertical: spacing.xs,
                borderBottomWidth: sizes.hairline,
                borderBottomColor: colors.divider,
              }}
            >
              <Feather
                name={ingrediente.tem ? "check" : "x"}
                size={sizes.icon}
                color={ingrediente.tem ? colors.success.fg : colors.danger.fg}
              />
              <View style={{ flex: 1 }}>
                <Texto>{ingrediente.nome}</Texto>
                <Texto variante="support" tom="textSecondary">
                  {ingrediente.tem ? "Na despensa" : "Falta"}
                </Texto>
              </View>
              <Texto
                variante="receipt"
                tom="textSecondary"
                style={{
                  width: "35%",
                  maxWidth: 150,
                  textAlign: "right",
                  flexShrink: 1,
                }}
              >
                {ingrediente.quantidade}
              </Texto>
            </View>
          ))}
        </View>

        <View style={{ flexDirection: "row", flexWrap: "wrap", gap: spacing.xs }}>
          <Chip
            titulo="Modo de preparo"
            selecionado={secao === "preparo"}
            onPress={() => setSecao(secao === "preparo" ? null : "preparo")}
          />
          {mostrarNutricao ? (
            <Chip
              titulo="Valores nutricionais"
              selecionado={secao === "nutricao"}
              onPress={() => setSecao(secao === "nutricao" ? null : "nutricao")}
            />
          ) : null}
        </View>

        {secao === "preparo" ? (
          <View style={{ gap: spacing.sm }}>
            {receita.modo_preparo.map((etapa, indice) => (
              <View key={`${indice}-${etapa}`} style={{ flexDirection: "row", gap: spacing.xs }}>
                <Texto variante="bodyStrong">{indice + 1}.</Texto>
                <Texto style={{ flex: 1 }}>{etapa}</Texto>
              </View>
            ))}
          </View>
        ) : null}

        {mostrarNutricao && secao === "nutricao" ? (
          <View style={{ gap: spacing.xs }}>
            <Texto variante="section">Por porção</Texto>
            <Selo tom="info" titulo="Estimado" />
            {valores.map(([nome, valor]) => (
              <View
                key={nome}
                style={{ flexDirection: "row", justifyContent: "space-between", gap: spacing.sm }}
              >
                <Texto variante="support">{nome}</Texto>
                <Texto variante="receipt">{valor}</Texto>
              </View>
            ))}
            <Texto variante="support" tom="textSecondary">
              Base: tabela TACO (Unicamp). Parte dos valores é estimada por IA e pode errar.
            </Texto>
          </View>
        ) : null}

        {receita.link ? (
          <Botao
            titulo="Ver receita original"
            icone="external-link"
            variante="terciario"
            onPress={() => void abrirLink()}
          />
        ) : null}
        {erroAoFazer ? <Aviso tom="danger" texto={erroAoFazer} /> : null}
        <Botao
          titulo="FAZER"
          icone="play"
          carregando={fazendo}
          desabilitado={fazendo}
          onPress={onFazer}
        />
        {erroLink ? <Aviso tom="danger" texto={erroLink} /> : null}
        <AvisoDeCuidado />
      </ScrollView>
    </Folha>
  );
}
