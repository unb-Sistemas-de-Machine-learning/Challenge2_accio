import { useRef, useState } from "react";
import type { ComponentRef } from "react";
import {
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  Text,
  TextInput,
  View,
} from "react-native";
import AppButton from "../components/AppButton";
import ChatMensagem from "../features/chat/components/ChatMensagem";
import { useChat } from "../features/chat/hooks/useChat";
import NotaRevisaoModal from "../features/notas/components/NotaRevisaoModal";
import { useEnvioNota } from "../features/notas/hooks/useEnvioNota";
import type { OrigemDaFoto } from "../features/notas/selecionarFoto";
import ReceitaResultadoModal from "../features/receitas/components/ReceitaResultadoModal";
import type { ReceitaDaResposta } from "../features/receitas/types";
import { colors } from "../theme/colors";

type ReceitaAberta = {
  receita: ReceitaDaResposta;
  mostrarNutricao: boolean;
};

export default function ChatPage() {
  const chat = useChat();
  const notas = useEnvioNota();
  const rolagem = useRef<ComponentRef<typeof ScrollView>>(null);
  const [aberta, setAberta] = useState<ReceitaAberta | null>(null);

  async function enviarNota(origem: OrigemDaFoto) {
    const notaId = await chat.enviarFoto(origem);
    if (notaId) await notas.abrirRascunho(notaId);
  }

  return (
    <KeyboardAvoidingView
      behavior={Platform.OS === "ios" ? "padding" : undefined}
      keyboardVerticalOffset={100}
      style={{ flex: 1 }}
    >
      <ScrollView
        ref={rolagem}
        onContentSizeChange={() => rolagem.current?.scrollToEnd()}
        contentContainerStyle={{ padding: 16, gap: 12 }}
      >
        {chat.mensagens.length === 0 ? (
          <Text style={{ color: colors.muted, lineHeight: 21 }}>
            Pergunte o que cozinhar com o que há em casa, atualize a despensa
            por texto (“comprei 12 ovos”) ou envie a foto de uma nota.
          </Text>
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
        {chat.enviando ? (
          <View style={{ flexDirection: "row", gap: 8 }}>
            <ActivityIndicator color={colors.primaryPressed} />
            <Text style={{ color: colors.muted }}>
              Pensando… pode levar um minuto.
            </Text>
          </View>
        ) : null}
        {chat.erro ? (
          <Text selectable style={{ color: colors.danger }}>
            {chat.erro}
          </Text>
        ) : null}
        {notas.resultado ? (
          <Text selectable style={{ color: colors.text }}>
            {notas.resultado}
          </Text>
        ) : null}
      </ScrollView>

      <View
        style={{
          gap: 8,
          padding: 12,
          borderTopWidth: 1,
          borderTopColor: colors.border,
          backgroundColor: colors.surface,
        }}
      >
        <View style={{ flexDirection: "row", gap: 8 }}>
          <View style={{ flex: 1 }}>
            <AppButton
              title="Foto da nota"
              variant="secondary"
              disabled={chat.enviando}
              onPress={() => void enviarNota("camera")}
            />
          </View>
          <View style={{ flex: 1 }}>
            <AppButton
              title="Da galeria"
              variant="secondary"
              disabled={chat.enviando}
              onPress={() => void enviarNota("galeria")}
            />
          </View>
        </View>
        <View style={{ flexDirection: "row", gap: 8 }}>
          <TextInput
            accessibilityLabel="Mensagem"
            placeholder="Escreva sua mensagem"
            placeholderTextColor={colors.muted}
            value={chat.texto}
            onChangeText={chat.setTexto}
            onSubmitEditing={() => void chat.enviar()}
            returnKeyType="send"
            style={{
              flex: 1,
              minHeight: 48,
              paddingHorizontal: 12,
              borderWidth: 1,
              borderRadius: 10,
              borderColor: colors.border,
              color: colors.text,
            }}
          />
          <AppButton
            title="Enviar"
            disabled={chat.enviando || !chat.texto.trim()}
            onPress={() => void chat.enviar()}
          />
        </View>
      </View>

      {aberta ? (
        <ReceitaResultadoModal
          receita={aberta.receita}
          mostrarNutricao={aberta.mostrarNutricao}
          onFechar={() => setAberta(null)}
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
