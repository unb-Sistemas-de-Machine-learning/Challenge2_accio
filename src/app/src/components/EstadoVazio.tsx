import type { ReactNode } from "react";
import { View } from "react-native";
import Ilustracao, { type NomeDoDesenho } from "../ilustracoes/Ilustracao";
import Moldura from "../ilustracoes/Moldura";
import { useTheme } from "../theme";
import Texto from "./Texto";

type Props = {
  desenho: NomeDoDesenho;
  titulo: string;
  texto: string;
  children?: ReactNode;
};

export default function EstadoVazio({ desenho, titulo, texto, children }: Props) {
  const { spacing } = useTheme();

  return (
    <View style={{ gap: spacing.sm }}>
      <Moldura tinta="neutro">
        <Ilustracao nome={desenho} largura={240} />
      </Moldura>
      <Texto variante="title2">{titulo}</Texto>
      <Texto tom="textSecondary">{texto}</Texto>
      {children}
    </View>
  );
}
