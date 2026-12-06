import { ActivityIndicator, Pressable, ScrollView, Text, TextInput, View } from "react-native";
import AppButton from "../../../components/AppButton";
import { colors } from "../../../theme/colors";

type Props = {
  email: string;
  perfil: "pratico" | "nutricao";
  setPerfil: (valor: "pratico" | "nutricao") => void;
  aversoesAlergias: string;
  setAversoesAlergias: (valor: string) => void;
  preferencias: string;
  setPreferencias: (valor: string) => void;
  carregando: boolean;
  salvando: boolean;
  saindo: boolean;
  erro: string;
  resultado: string;
  erroSessao: string;
  onSalvar: () => void;
  onSair: () => void;
};

export default function PerfilForm({
  email,
  perfil,
  setPerfil,
  aversoesAlergias,
  setAversoesAlergias,
  preferencias,
  setPreferencias,
  carregando,
  salvando,
  saindo,
  erro,
  resultado,
  erroSessao,
  onSalvar,
  onSair,
}: Props) {
  return (
    <ScrollView contentContainerStyle={{ padding: 20, gap: 14 }}>
      <Text style={{ color: colors.text, fontSize: 22, fontWeight: "bold" }}>
        Perfil
      </Text>
      <Text style={{ color: colors.muted }}>{email}</Text>

      {carregando ? (
        <ActivityIndicator size="large" color={colors.primaryPressed} />
      ) : (
        <>
          <Text style={{ color: colors.muted }}>
            Suas preferências são salvas nesta conta e usadas para orientar as
            sugestões de receitas.
          </Text>

          <View style={{ gap: 8 }}>
            <Text style={{ color: colors.text, fontWeight: "bold" }}>
              Modo do perfil
            </Text>
            <View style={{ flexDirection: "row", gap: 10 }}>
              {(
                [
                  ["pratico", "Prático"],
                  ["nutricao", "Nutrição"],
                ] as const
              ).map(([valor, titulo]) => {
                const selecionado = perfil === valor;
                return (
                  <Pressable
                    key={valor}
                    accessibilityRole="radio"
                    accessibilityState={{ checked: selecionado }}
                    onPress={() => setPerfil(valor)}
                    style={{
                      flex: 1,
                      minHeight: 46,
                      justifyContent: "center",
                      alignItems: "center",
                      borderWidth: 1,
                      borderColor: selecionado ? colors.primaryPressed : colors.border,
                      borderRadius: 8,
                      backgroundColor: selecionado
                        ? colors.primarySoft
                        : colors.surface,
                    }}
                  >
                    <Text style={{ color: colors.text, fontWeight: "600" }}>
                      {titulo}
                    </Text>
                  </Pressable>
                );
              })}
            </View>
          </View>

          <View style={{ gap: 6 }}>
            <Text style={{ color: colors.text, fontWeight: "bold" }}>
              Aversões e alergias
            </Text>
            <TextInput
              value={aversoesAlergias}
              onChangeText={setAversoesAlergias}
              placeholder="Ex.: amendoim, camarão, coentro"
              placeholderTextColor={colors.muted}
              accessibilityLabel="Aversões e alergias, separadas por vírgula"
              multiline
              textAlignVertical="top"
              style={campoStyle}
            />
          </View>

          <View style={{ gap: 6 }}>
            <Text style={{ color: colors.text, fontWeight: "bold" }}>
              Preferências
            </Text>
            <TextInput
              value={preferencias}
              onChangeText={setPreferencias}
              placeholder="Ex.: vegetariano, comida apimentada, baixo custo"
              placeholderTextColor={colors.muted}
              accessibilityLabel="Preferências alimentares, separadas por vírgula"
              multiline
              textAlignVertical="top"
              style={campoStyle}
            />
          </View>

          {erro ? (
            <Text accessibilityRole="alert" style={{ color: colors.danger }}>
              {erro}
            </Text>
          ) : null}
          {resultado ? (
            <Text style={{ color: colors.text }}>{resultado}</Text>
          ) : null}
          <AppButton
            title={salvando ? "Salvando..." : "Salvar preferências"}
            onPress={onSalvar}
            disabled={salvando}
          />
        </>
      )}

      {erroSessao ? (
        <Text accessibilityRole="alert" style={{ color: colors.danger }}>
          {erroSessao}
        </Text>
      ) : null}
      <AppButton
        title={saindo ? "Saindo..." : "Sair da conta"}
        onPress={onSair}
        disabled={saindo}
        variant="secondary"
      />
    </ScrollView>
  );
}

const campoStyle = {
  minHeight: 96,
  borderWidth: 1,
  borderColor: colors.border,
  padding: 12,
  borderRadius: 8,
  color: colors.text,
  backgroundColor: colors.surface,
};
