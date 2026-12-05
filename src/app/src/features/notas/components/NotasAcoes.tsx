import { Text, View } from "react-native";
import AppButton from "../../../components/AppButton";
import { colors } from "../../../theme/colors";

type Props = {
  resultado: string;
  enviando: boolean;
  onAnexarFoto: () => void;
  onTirarFoto: () => void;
};

export default function NotasAcoes({
  resultado,
  enviando,
  onAnexarFoto,
  onTirarFoto,
}: Props) {
  return (
    <View style={{ gap: 10 }}>
      <Text
        style={{
          color: colors.text,
          fontSize: 15,
          fontWeight: "700",
        }}
      >
        Usar nota fiscal
      </Text>
      <AppButton
        title="Escolher foto da galeria"
        onPress={onAnexarFoto}
        disabled={enviando}
      />
      <AppButton
        title="Tirar foto da nota"
        onPress={onTirarFoto}
        disabled={enviando}
        variant="secondary"
      />
      {resultado ? (
        <Text selectable style={{ color: colors.text, lineHeight: 20 }}>
          {resultado}
        </Text>
      ) : null}
    </View>
  );
}
