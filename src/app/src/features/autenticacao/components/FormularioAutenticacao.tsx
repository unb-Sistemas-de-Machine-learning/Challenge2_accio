import { Link } from "expo-router";
import { useState } from "react";
import { KeyboardAvoidingView, Platform, ScrollView, View } from "react-native";
import { useAutenticacao } from "../../../auth/ContextoAutenticacao";
import Aviso from "../../../components/Aviso";
import Botao from "../../../components/Botao";
import Campo from "../../../components/Campo";
import Logotipo from "../../../components/Logotipo";
import Texto from "../../../components/Texto";
import Ilustracao from "../../../ilustracoes/Ilustracao";
import Moldura from "../../../ilustracoes/Moldura";
import { useTheme } from "../../../theme";
import { mensagemDeFalha } from "../../../api/cliente";

type Props = { modo: "login" | "cadastro" };

export default function FormularioAutenticacao({ modo }: Props) {
  const { entrar, cadastrar } = useAutenticacao();
  const { colors, screenPadding, spacing } = useTheme();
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
        mensagemDeFalha(falha, "Não foi possível autenticar a conta."),
      );
    } finally {
      setEnviando(false);
    }
  }

  return (
    <KeyboardAvoidingView
      behavior={Platform.OS === "ios" ? "padding" : undefined}
      style={{ flex: 1, backgroundColor: colors.background }}
    >
      <ScrollView
        keyboardShouldPersistTaps="handled"
        contentContainerStyle={{
          flexGrow: 1,
          justifyContent: "center",
          gap: spacing.md,
          padding: screenPadding,
        }}
      >
        <View style={{ gap: spacing.sm }}>
          <Moldura tinta="tomate">
            <Ilustracao nome="feira" largura={260} />
          </Moldura>
          <Logotipo largura={160} />
          <Texto variante="title1">
            {cadastro ? "Crie sua conta" : "Mais vida no seu dia."}
          </Texto>
          <Texto tom="textSecondary">
            {cadastro
              ? "Sua despensa e suas preferências ficam só com você."
              : "Começando pelo que você já tem em casa."}
          </Texto>
        </View>

        <Campo
          rotulo="E-mail"
          value={email}
          onChangeText={setEmail}
          autoCapitalize="none"
          autoComplete="email"
          keyboardType="email-address"
          textContentType="emailAddress"
          placeholder="voce@exemplo.com"
        />
        <Campo
          rotulo="Senha"
          value={senha}
          onChangeText={setSenha}
          autoCapitalize="none"
          autoComplete={cadastro ? "new-password" : "current-password"}
          textContentType={cadastro ? "newPassword" : "password"}
          secureTextEntry
          placeholder="Mínimo de 8 caracteres"
        />

        {erro ? (
          <Aviso
            tom="danger"
            titulo={cadastro ? "Não deu para criar a conta" : "Não deu para entrar"}
            texto={erro}
          />
        ) : null}

        <Botao
          titulo={cadastro ? "Criar conta" : "Entrar"}
          carregando={enviando}
          onPress={() => void enviar()}
        />

        <Link href={cadastro ? "/login" : "/cadastro"} asChild>
          <Texto
            accessibilityRole="link"
            variante="button"
            tom="link"
            style={{ textAlign: "center", paddingVertical: spacing.sm }}
          >
            {cadastro ? "Já tenho uma conta" : "Ainda não tenho conta"}
          </Texto>
        </Link>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}
