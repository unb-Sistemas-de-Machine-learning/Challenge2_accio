import { useRef, useState } from "react";
import type { ComponentRef } from "react";
import { KeyboardAvoidingView, Platform, ScrollView, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Aviso from "../../components/Aviso";
import Botao from "../../components/Botao";
import BotaoDoMenu from "../../components/BotaoDoMenu";
import BotaoIcone from "../../components/BotaoIcone";
import Campo from "../../components/Campo";
import Carregando from "../../components/Carregando";
import Chip from "../../components/Chip";
import Texto from "../../components/Texto";
import ChatMensagem from "../../features/chat/components/ChatMensagem";
import { useChat } from "../../features/chat/hooks/useChat";
import NotaRevisaoModal from "../../features/notas/components/NotaRevisaoModal";
import { useEnvioNota } from "../../features/notas/hooks/useEnvioNota";
import type { OrigemDaFoto } from "../../features/notas/selecionarFoto";
import { abrirPreparo } from "../../features/receitas/navigation";
import { useRegistrarUso } from "../../features/receitas/hooks/useRegistrarUso";
import ReceitaResultadoModal from "../../features/receitas/components/ReceitaResultadoModal";
import type { ReceitaDaResposta } from "../../features/receitas/types";
import Ilustracao from "../../ilustracoes/Ilustracao";
import Moldura from "../../ilustracoes/Moldura";
import { useTheme } from "../../theme";

const SUGESTOES = ["O que dá pra fazer hoje?", "Comprei 12 ovos", "O que tenho em casa?"];

type ReceitaAberta = {
  receita: ReceitaDaResposta;
  mostrarNutricao: boolean;
};

export default function ChatPage() {
  const { colors, screenPadding, sizes, spacing } = useTheme();
  const insets = useSafeAreaInsets();
  const chat = useChat();
  const notas = useEnvioNota();
  const uso = useRegistrarUso();
  const rolagem = useRef<ComponentRef<typeof ScrollView>>(null);
  const [aberta, setAberta] = useState<ReceitaAberta | null>(null);
  const entradaDesabilitada =
    chat.enviando || chat.carregandoHistorico || !chat.historicoCarregado;

  async function enviarNota(origem: OrigemDaFoto) {
    const notaId = await chat.enviarFoto(origem);
    if (notaId) await notas.abrirRascunho(notaId);
  }

  async function fazerReceita() {
    if (!aberta) return;
    const registro = await uso.registrar(aberta.receita, aberta.mostrarNutricao);
    if (!registro) return;
    setAberta(null);
    abrirPreparo(registro);
  }

  return (
    <KeyboardAvoidingView
      behavior={Platform.OS === "ios" ? "padding" : undefined}
      style={{ flex: 1, backgroundColor: colors.background }}
    >
      <ScrollView
        ref={rolagem}
        onContentSizeChange={() => rolagem.current?.scrollToEnd()}
        keyboardShouldPersistTaps="handled"
        contentContainerStyle={{
          gap: spacing.sm,
          paddingTop: insets.top + spacing.xs,
          paddingHorizontal: screenPadding,
          paddingBottom: spacing.md,
        }}
      >
        <BotaoDoMenu />
        <Texto variante="title1">Converse com a VIMA</Texto>
        {chat.carregandoHistorico && chat.mensagens.length === 0 ? (
          <Carregando texto="Carregando sua conversa." />
        ) : null}
        {chat.historicoCarregado && chat.mensagens.length === 0 ? (
          <>
            <Moldura tinta="oliva">
              <Ilustracao nome="feira" largura={240} />
            </Moldura>
            <Texto tom="textSecondary">
              Pergunte o que cozinhar, atualize a despensa por texto ou envie a foto de uma nota.
            </Texto>
            <View style={{ flexDirection: "row", flexWrap: "wrap", gap: spacing.xs }}>
              {SUGESTOES.map((sugestao) => (
                <Chip key={sugestao} titulo={sugestao} onPress={() => chat.setTexto(sugestao)} />
              ))}
            </View>
          </>
        ) : null}
        {chat.mensagens.map((mensagem) => (
          <ChatMensagem
            key={mensagem.id}
            mensagem={mensagem}
            onAbrirReceita={(receita, mostrarNutricao) =>
              setAberta({ receita, mostrarNutricao })
            }
          />
        ))}
        {chat.enviando ? <Carregando texto="Estou pensando. Pode levar um minuto." /> : null}
        {chat.erro ? <Aviso tom="danger" texto={chat.erro} /> : null}
        {!chat.historicoCarregado && !chat.carregandoHistorico ? (
          <Botao
            titulo="Tentar carregar histórico"
            variante="secundario"
            onPress={() => void chat.carregarHistorico()}
          />
        ) : null}
        {notas.aviso ? <Aviso {...notas.aviso} /> : null}
      </ScrollView>

      <View
        style={{
          flexDirection: "row",
          alignItems: "center",
          gap: spacing.xxs,
          padding: spacing.xs,
          borderTopWidth: sizes.hairline,
          borderTopColor: colors.divider,
          backgroundColor: colors.surface,
        }}
      >
        <BotaoIcone
          icone="camera"
          accessibilityLabel="Fotografar uma nota"
          desabilitado={entradaDesabilitada}
          onPress={() => void enviarNota("camera")}
        />
        <BotaoIcone
          icone="image"
          accessibilityLabel="Enviar nota da galeria"
          desabilitado={entradaDesabilitada}
          onPress={() => void enviarNota("galeria")}
        />
        <View style={{ flex: 1 }}>
          <Campo
            accessibilityLabel="Mensagem"
            placeholder="Escreva sua mensagem"
            value={chat.texto}
            onChangeText={chat.setTexto}
            onSubmitEditing={() => void chat.enviar()}
            returnKeyType="send"
          />
        </View>
        <BotaoIcone
          icone="send"
          accessibilityLabel="Enviar mensagem"
          destaque
          desabilitado={entradaDesabilitada || !chat.texto.trim()}
          onPress={() => void chat.enviar()}
        />
      </View>

      {aberta ? (
        <ReceitaResultadoModal
          receita={aberta.receita}
          mostrarNutricao={aberta.mostrarNutricao}
          onFechar={() => setAberta(null)}
          onFazer={() => void fazerReceita()}
          fazendo={uso.registrando}
          erroAoFazer={uso.erro}
        />
      ) : null}
      {notas.rascunho ? (
        <NotaRevisaoModal
          key={notas.rascunho.nota_id}
          rascunho={notas.rascunho}
          confirmando={notas.confirmando}
          cancelando={notas.cancelando}
          erro={notas.erro}
          onConcluir={notas.concluirNota}
          onCancelar={() => void notas.cancelarNota()}
        />
      ) : null}
    </KeyboardAvoidingView>
  );
}
