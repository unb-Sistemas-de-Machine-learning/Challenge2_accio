import FontAwesome from "@expo/vector-icons/FontAwesome";
import { usePathname, useRouter } from "expo-router";
import { useState } from "react";
import { Modal, Pressable, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useAutenticacao } from "../auth/ContextoAutenticacao";
import { colors } from "../theme/colors";

const ROTAS = [
  { titulo: "Início", caminho: "/", grupo: "Navegação" },
  { titulo: "Despensa", caminho: "/despensa", grupo: "Principais" },
  { titulo: "Chat", caminho: "/chat", grupo: "Principais" },
  { titulo: "Receitas", caminho: "/receitas", grupo: "Principais" },
  { titulo: "Perfil", caminho: "/perfil", grupo: "Conta" },
  { titulo: "Health", caminho: "/health", grupo: "Test" },
] as const;

export default function Navbar() {
  const router = useRouter();
  const pathname = usePathname();
  const insets = useSafeAreaInsets();
  const { sair } = useAutenticacao();
  const [menuAberto, setMenuAberto] = useState(false);
  const [erroSessao, setErroSessao] = useState("");
  const [saindo, setSaindo] = useState(false);
  const tituloAtual =
    ROTAS.find((rota) => rota.caminho === pathname)?.titulo ?? "Gestor de Despensa";

  async function encerrarSessao() {
    setSaindo(true);
    setErroSessao("");
    try {
      await sair();
    } catch (falha) {
      setErroSessao(
        falha instanceof Error
          ? falha.message
          : "Não foi possível encerrar a sessão.",
      );
      setSaindo(false);
    }
  }

  function voltar() {
    if (router.canGoBack()) {
      router.back();
    } else {
      router.replace("/");
    }
  }

  return (
    <>
      <View
        style={{
          minHeight: 56 + insets.top,
          paddingTop: insets.top,
          paddingHorizontal: 12,
          paddingBottom: 8,
          flexDirection: "row",
          alignItems: "center",
          justifyContent: "space-between",
          backgroundColor: colors.primary,
          borderBottomWidth: 1,
          borderBottomColor: colors.primaryPressed,
        }}
      >
        {pathname === "/" ? (
          <View style={{ width: 82 }} />
        ) : (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Voltar"
            onPress={voltar}
            style={{
              width: 82,
              height: 44,
              flexDirection: "row",
              alignItems: "center",
              gap: 6,
            }}
          >
            <FontAwesome name="arrow-left" size={16} color={colors.text} />
            <Text style={{ color: colors.text, fontWeight: "600" }}>Voltar</Text>
          </Pressable>
        )}
        <Text
          style={{
            flex: 1,
            textAlign: "center",
            fontSize: 16,
            fontWeight: "bold",
            color: colors.text,
          }}
        >
          {tituloAtual}
        </Text>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Abrir outras funções"
          accessibilityState={{ expanded: menuAberto }}
          onPress={() => {
            setErroSessao("");
            setMenuAberto(true);
          }}
          style={{
            width: 82,
            height: 44,
            flexDirection: "row",
            alignItems: "center",
            justifyContent: "flex-end",
            gap: 6,
          }}
        >
          <Text style={{ color: colors.text, fontWeight: "600" }}>Funções</Text>
          <FontAwesome name="chevron-down" size={12} color={colors.text} />
        </Pressable>
      </View>

      <Modal
        visible={menuAberto}
        transparent
        animationType="fade"
        onRequestClose={() => setMenuAberto(false)}
      >
        <View style={{ flex: 1 }}>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Fechar menu"
            onPress={() => setMenuAberto(false)}
            style={{
              position: "absolute",
              top: 0,
              left: 0,
              right: 0,
              bottom: 0,
              backgroundColor: colors.overlay,
            }}
          />
          <View
            style={{
              position: "absolute",
              top: insets.top + 52,
              right: 12,
              minWidth: 190,
              paddingVertical: 6,
              borderRadius: 10,
              backgroundColor: colors.surface,
              elevation: 8,
              shadowColor: "#000",
              shadowOpacity: 0.18,
              shadowRadius: 8,
              shadowOffset: { width: 0, height: 3 },
            }}
          >
            {Array.from(new Set(ROTAS.map((rota) => rota.grupo))).map((grupo) => {
              const rotasDoGrupo = ROTAS.filter(
                (rota) => rota.grupo === grupo && rota.caminho !== pathname,
              );
              if (rotasDoGrupo.length === 0) return null;

              return (
                <View key={grupo}>
                  <Text
                    style={{
                      paddingHorizontal: 16,
                      paddingTop: 10,
                      paddingBottom: 4,
                      color: colors.muted,
                      fontSize: 11,
                      fontWeight: "700",
                      textTransform: "uppercase",
                    }}
                  >
                    {grupo}
                  </Text>
                  {rotasDoGrupo.map((rota) => (
                    <Pressable
                      key={rota.caminho}
                      accessibilityRole="button"
                      onPress={() => {
                        setMenuAberto(false);
                        router.push(rota.caminho);
                      }}
                      style={{
                        paddingHorizontal: 16,
                        paddingVertical: 10,
                      }}
                    >
                      <Text style={{ color: colors.text }}>{rota.titulo}</Text>
                    </Pressable>
                  ))}
                </View>
              );
            })}
            <View
              style={{
                height: 1,
                marginHorizontal: 12,
                marginTop: 6,
                backgroundColor: colors.border,
              }}
            />
            {erroSessao ? (
              <Text
                accessibilityRole="alert"
                style={{
                  paddingHorizontal: 16,
                  paddingTop: 10,
                  color: colors.danger,
                  fontSize: 12,
                }}
              >
                {erroSessao}
              </Text>
            ) : null}
            <Pressable
              accessibilityRole="button"
              accessibilityState={{ disabled: saindo }}
              disabled={saindo}
              onPress={() => void encerrarSessao()}
              style={{ paddingHorizontal: 16, paddingVertical: 12 }}
            >
              <Text style={{ color: colors.danger, fontWeight: "600" }}>
                {saindo ? "Saindo..." : "Sair da conta"}
              </Text>
            </Pressable>
          </View>
        </View>
      </Modal>
    </>
  );
}
