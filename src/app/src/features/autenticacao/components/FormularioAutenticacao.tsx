import { useState } from "react";
import { Link } from "expo-router";
import { KeyboardAvoidingView, Platform, Text, TextInput, View } from "react-native";
import AppButton from "../../../components/AppButton";
import { useAutenticacao } from "../../../auth/ContextoAutenticacao";
import { colors } from "../../../theme/colors";

type Props = { modo: "login" | "cadastro" };

export default function FormularioAutenticacao({ modo }: Props) {
  const { entrar, cadastrar } = useAutenticacao();
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState("");
  const cadastro = modo === "cadastro";

  async function enviar() {
    setErro("");
    setEnviando(true);
    try {
      const credenciais = { email: email.trim(), senha };
      if (cadastro) {
        await cadastrar(credenciais);
      } else {
        await entrar(credenciais);
      }
    } catch (falha) {
      setErro(
        falha instanceof Error
          ? falha.message
          : "Não foi possível autenticar a conta.",
      );
    } finally {
      setEnviando(false);
    }
  }

  return (
    <KeyboardAvoidingView
      behavior={Platform.OS === "ios" ? "padding" : undefined}
      style={{ flex: 1 }}
    >
      <View
        style={{
          flex: 1,
          justifyContent: "center",
          alignSelf: "center",
          width: "100%",
          maxWidth: 480,
          padding: 24,
          gap: 16,
        }}
      >
        <View style={{ gap: 6 }}>
          <Text style={{ color: colors.text, fontSize: 26, fontWeight: "bold" }}>
            {cadastro ? "Criar conta" : "Entrar"}
          </Text>
          <Text style={{ color: colors.muted }}>
            {cadastro
              ? "Crie sua conta para manter sua despensa e preferências privadas."
              : "Entre para acessar sua despensa e suas preferências."}
          </Text>
        </View>

        <View style={{ gap: 6 }}>
          <Text style={{ color: colors.text, fontWeight: "600" }}>E-mail</Text>
          <TextInput
            value={email}
            onChangeText={setEmail}
            autoCapitalize="none"
            autoComplete="email"
            keyboardType="email-address"
            textContentType="emailAddress"
            accessibilityLabel="E-mail"
            placeholder="voce@exemplo.com"
            placeholderTextColor={colors.muted}
            style={campoStyle}
          />
        </View>

        <View style={{ gap: 6 }}>
          <Text style={{ color: colors.text, fontWeight: "600" }}>Senha</Text>
          <TextInput
            value={senha}
            onChangeText={setSenha}
            autoCapitalize="none"
            autoComplete={cadastro ? "new-password" : "current-password"}
            textContentType={cadastro ? "newPassword" : "password"}
            secureTextEntry
            accessibilityLabel="Senha"
            placeholder="Mínimo de 8 caracteres"
            placeholderTextColor={colors.muted}
            style={campoStyle}
          />
        </View>

        {erro ? (
          <Text accessibilityRole="alert" style={{ color: colors.danger }}>
            {erro}
          </Text>
        ) : null}

        <AppButton
          title={cadastro ? "Criar conta" : "Entrar"}
          onPress={() => void enviar()}
          disabled={enviando}
        />

        <Link href={cadastro ? "/login" : "/cadastro"} asChild>
          <Text style={{ color: colors.primaryPressed, textAlign: "center" }}>
            {cadastro ? "Já tenho uma conta" : "Ainda não tenho conta"}
          </Text>
        </Link>
      </View>
    </KeyboardAvoidingView>
  );
}

const campoStyle = {
  borderWidth: 1,
  borderColor: colors.border,
  padding: 12,
  borderRadius: 8,
  color: colors.text,
  backgroundColor: colors.surface,
};
