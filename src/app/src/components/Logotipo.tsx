import { View } from "react-native";
import { SvgXml } from "react-native-svg";
import { MARCA } from "../ilustracoes/marca";
import { useTheme } from "../theme";

export default function Logotipo({ largura, creme = false }: { largura: number; creme?: boolean }) {
  const { scheme } = useTheme();
  const desenho = creme
    ? MARCA.wordmarkCreme
    : scheme === "dark"
      ? MARCA.wordmarkEscuro
      : MARCA.wordmark;

  return (
    <View accessible accessibilityRole="image" accessibilityLabel="VIMA">
      <SvgXml xml={desenho} width={largura} height={(largura * 145) / 399.9} />
    </View>
  );
}
