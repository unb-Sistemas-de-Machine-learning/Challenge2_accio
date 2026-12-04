import { ScrollView, Text, View } from "react-native";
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
    <ScrollView contentContainerStyle={{ flexGrow: 1, justifyContent: "center", padding: 24 }}>
      <View style={{ gap: 16 }}>
        <Text
          style={{
            color: colors.text,
            fontSize: 22,
            fontWeight: "bold",
            textAlign: "center",
          }}
        >
          Enviar nota
        </Text>
        <AppButton
          title="Anexar uma foto"
          onPress={onAnexarFoto}
          disabled={enviando}
        />
        <AppButton
          title="Tirar foto agora"
          onPress={onTirarFoto}
          disabled={enviando}
          variant="secondary"
        />
        {resultado ? (
          <Text selectable style={{ color: colors.text }}>{resultado}</Text>
        ) : null}
      </View>
    </ScrollView>
  );
}
