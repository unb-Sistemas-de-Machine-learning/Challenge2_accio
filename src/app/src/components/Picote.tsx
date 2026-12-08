import { useState } from "react";
import { View } from "react-native";
import Svg, { Path } from "react-native-svg";

const DENTE = 12;
const ALTURA = 8;

export default function Picote({ cor, posicao }: { cor: string; posicao: "topo" | "base" }) {
  const [largura, setLargura] = useState(0);
  const dentes = Math.ceil(largura / DENTE);
  const [raiz, ponta] = posicao === "base" ? [0, ALTURA] : [ALTURA, 0];
  const caminho = Array.from(
    { length: dentes },
    (_, i) => `L${i * DENTE + DENTE / 2} ${ponta} L${(i + 1) * DENTE} ${raiz}`,
  ).join(" ");

  return (
    <View
      onLayout={(evento) => setLargura(evento.nativeEvent.layout.width)}
      style={{ height: ALTURA, overflow: "hidden" }}
    >
      {dentes ? (
        <Svg width={largura} height={ALTURA}>
          <Path d={`M0 ${raiz} ${caminho} Z`} fill={cor} />
        </Svg>
      ) : null}
    </View>
  );
}
