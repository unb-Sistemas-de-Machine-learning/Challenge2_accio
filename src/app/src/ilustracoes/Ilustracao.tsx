import { View } from "react-native";
import { SvgXml } from "react-native-svg";
import { DESENHOS } from "./desenhos";

export type NomeDoDesenho = keyof typeof DESENHOS;

const PROPORCAO: Partial<Record<NomeDoDesenho, number>> = {
  notaComIngredientes: 240 / 150,
  feira: 220 / 104,
};

export default function Ilustracao({ nome, largura }: { nome: NomeDoDesenho; largura: number }) {
  return (
    <View accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
      <SvgXml xml={DESENHOS[nome]} width={largura} height={largura / (PROPORCAO[nome] ?? 1)} />
    </View>
  );
}
