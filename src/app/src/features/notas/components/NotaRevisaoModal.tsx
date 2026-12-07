import FontAwesome from "@expo/vector-icons/FontAwesome";
import { useState } from "react";
import {
  Modal,
  Pressable,
  ScrollView,
  Text,
  TextInput,
  View,
} from "react-native";
import AppButton from "../../../components/AppButton";
import { UNIDADES } from "../../despensa/types";
import { colors } from "../../../theme/colors";
import type { ItemConfirmacaoNota, RascunhoDaNota } from "../types";

type Props = {
  rascunho: RascunhoDaNota;
  confirmando: boolean;
  cancelando: boolean;
  erro: string;
  onConcluir: (itens: ItemConfirmacaoNota[]) => Promise<boolean>;
  onCancelar: () => void;
};

type ItemEmRevisao = {
  id: number;
  descricao: string;
  quantidade: string;
  unidade: RascunhoDaNota["itens"][number]["unidade"];
  completarNome: boolean;
  completarQuantidade: boolean;
  editando: boolean;
  fora: boolean;
};

function criarItens(rascunho: RascunhoDaNota): ItemEmRevisao[] {
  return rascunho.itens.map((item) => ({
    id: item.id,
    descricao: item.descricao,
    quantidade:
      item.quantidade === null ? "" : String(item.quantidade).replace(".", ","),
    unidade: item.unidade,
    completarNome: !item.descricao.trim(),
    completarQuantidade: item.quantidade === null,
    editando: false,
    fora: item.alimento === false,
  }));
}

function quantidadeValida(valor: string): boolean {
  const numero = Number(valor.replace(",", "."));
  return Number.isFinite(numero) && numero > 0;
}

export default function NotaRevisaoModal({
  rascunho,
  confirmando,
  cancelando,
  erro,
  onConcluir,
  onCancelar,
}: Props) {
  const [itens, setItens] = useState(() => criarItens(rascunho));
  const [erroValidacao, setErroValidacao] = useState("");
  const ocupada = confirmando || cancelando;
  const incluidos = itens.filter((item) => !item.fora);
  const deFora = itens.filter((item) => item.fora);
  const naoPareceDeMercado =
    rascunho.itens.filter((item) => item.alimento === false).length * 2 >
    rascunho.itens.length;
  const temCamposPendentes = incluidos.some(
    (item) =>
      !item.descricao.trim() ||
      !quantidadeValida(item.quantidade),
  );

  function atualizarItem(
    id: number,
    campo: "descricao" | "quantidade",
    valor: string,
  ) {
    setItens((atuais) =>
      atuais.map((item) =>
        item.id === id ? { ...item, [campo]: valor } : item,
      ),
    );
    setErroValidacao("");
  }

  function alternarEdicao(id: number) {
    setItens((atuais) =>
      atuais.map((item) =>
        item.id === id ? { ...item, editando: !item.editando } : item,
      ),
    );
  }

  function atualizarUnidade(
    id: number,
    unidade: RascunhoDaNota["itens"][number]["unidade"],
  ) {
    setItens((atuais) =>
      atuais.map((item) => (item.id === id ? { ...item, unidade } : item)),
    );
  }

  function incluir(id: number) {
    setItens((atuais) =>
      atuais.map((item) => (item.id === id ? { ...item, fora: false } : item)),
    );
  }

  async function concluir() {
    if (temCamposPendentes) {
      setErroValidacao("Preencha nome e quantidade ou remova o item incompleto.");
      return;
    }

    const itensConfirmados = incluidos.map((item) => ({
      item_id: item.id,
      descricao: item.descricao.trim(),
      quantidade: Number(item.quantidade.replace(",", ".")),
      unidade: item.unidade,
    }));
    await onConcluir(itensConfirmados);
  }

  return (
    <Modal
      visible
      transparent
      animationType="slide"
      onRequestClose={() => {
        if (!ocupada) onCancelar();
      }}
    >
      <View style={{ flex: 1, justifyContent: "center", padding: 16 }}>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Cancelar revisão da nota"
          disabled={ocupada}
          onPress={onCancelar}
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
            maxHeight: "90%",
            gap: 12,
            padding: 18,
            borderRadius: 14,
            backgroundColor: colors.surface,
          }}
        >
          <Text style={{ color: colors.text, fontSize: 20, fontWeight: "700" }}>
            Revise os itens lidos
          </Text>
          {rascunho.repetida ? (
            <Text style={{ color: colors.muted }}>
              Esta nota já foi enviada. Você está revisando o rascunho existente.
            </Text>
          ) : null}
          {naoPareceDeMercado ? (
            <Text style={{ color: colors.danger }}>
              Esta nota não parece de supermercado. Confira antes de concluir ou
              cancele.
            </Text>
          ) : null}
          <Text style={{ color: colors.muted }}>
            Os itens completos já estão aceitos. Complete os campos vazios ou
            remova os itens que não deseja adicionar.
          </Text>

          <ScrollView
            keyboardShouldPersistTaps="handled"
            contentContainerStyle={{ gap: 10 }}
          >
            {incluidos.length === 0 ? (
              <Text style={{ color: colors.muted }}>
                Nenhum item será adicionado à despensa.
              </Text>
            ) : null}
            {incluidos.map((item, indice) => (
              <View
                key={item.id}
                style={{
                  gap: 8,
                  padding: 12,
                  borderWidth: 1,
                  borderColor: colors.border,
                  borderRadius: 10,
                  backgroundColor: colors.background,
                }}
              >
                <View
                  style={{
                    flexDirection: "row",
                    alignItems: "center",
                    justifyContent: "space-between",
                  }}
                >
                  <Text style={{ color: colors.muted, fontSize: 12 }}>
                    Item {indice + 1}
                  </Text>
                  <View style={{ flexDirection: "row", alignItems: "center" }}>
                    <Pressable
                      accessibilityRole="button"
                      accessibilityLabel={
                        item.editando
                          ? `Finalizar edição do item ${indice + 1}`
                          : `Editar item ${indice + 1}`
                      }
                      accessibilityState={{ disabled: ocupada }}
                      disabled={ocupada}
                      onPress={() => alternarEdicao(item.id)}
                      style={{ padding: 8 }}
                    >
                      <FontAwesome
                        name={item.editando ? "check" : "pencil"}
                        size={17}
                        color={colors.text}
                      />
                    </Pressable>
                    <Pressable
                      accessibilityRole="button"
                      accessibilityLabel={`Remover item ${indice + 1}`}
                      accessibilityState={{ disabled: ocupada }}
                      disabled={ocupada}
                      onPress={() => {
                        setItens((atuais) =>
                          atuais.filter((atual) => atual.id !== item.id),
                        );
                        setErroValidacao("");
                      }}
                      style={{ padding: 8 }}
                    >
                      <FontAwesome
                        name="trash"
                        size={17}
                        color={colors.danger}
                      />
                    </Pressable>
                  </View>
                </View>
                {item.completarNome || item.editando ? (
                  <TextInput
                    value={item.descricao}
                    onChangeText={(valor) =>
                      atualizarItem(item.id, "descricao", valor)
                    }
                    placeholder="Nome do produto (obrigatório)"
                    placeholderTextColor={colors.muted}
                    accessibilityLabel={`Nome do item ${indice + 1}`}
                    editable={!ocupada}
                    style={inputStyle}
                  />
                ) : (
                  <Text style={{ color: colors.text, fontWeight: "600" }}>
                    {item.descricao}
                  </Text>
                )}
                {item.completarQuantidade || item.editando ? (
                  <View style={{ gap: 8 }}>
                    <View
                      style={{
                        flexDirection: "row",
                        alignItems: "center",
                        gap: 8,
                      }}
                    >
                      <TextInput
                        value={item.quantidade}
                        onChangeText={(valor) =>
                          atualizarItem(item.id, "quantidade", valor)
                        }
                        keyboardType="decimal-pad"
                        placeholder="Quantidade (obrigatória)"
                        placeholderTextColor={colors.muted}
                        accessibilityLabel={`Quantidade do item ${indice + 1}`}
                        editable={!ocupada}
                        style={[inputStyle, { flex: 1 }]}
                      />
                      {!item.editando ? (
                        <Text style={{ color: colors.text }}>
                          {item.unidade}
                        </Text>
                      ) : null}
                    </View>
                    {item.editando ? (
                      <View
                        style={{ gap: 6 }}
                      >
                        <Text style={{ color: colors.muted }}>Unidade</Text>
                        <View
                          style={{
                            flexDirection: "row",
                            flexWrap: "wrap",
                            gap: 6,
                          }}
                        >
                          {UNIDADES.map((unidade) => (
                            <Pressable
                              key={unidade}
                              accessibilityRole="button"
                              accessibilityLabel={`Unidade ${unidade}`}
                              accessibilityState={{
                                selected: item.unidade === unidade,
                                disabled: ocupada,
                              }}
                              disabled={ocupada}
                              onPress={() =>
                                atualizarUnidade(item.id, unidade)
                              }
                              style={{
                                borderWidth: 1,
                                borderColor:
                                  item.unidade === unidade
                                    ? colors.primary
                                    : colors.border,
                                backgroundColor:
                                  item.unidade === unidade
                                    ? colors.primarySoft
                                    : colors.surface,
                                borderRadius: 8,
                                paddingHorizontal: 8,
                                paddingVertical: 6,
                              }}
                            >
                              <Text style={{ color: colors.text }}>
                                {unidade}
                              </Text>
                            </Pressable>
                          ))}
                        </View>
                      </View>
                    ) : null}
                  </View>
                ) : (
                  <Text style={{ color: colors.text }}>
                    {item.quantidade} {item.unidade}
                  </Text>
                )}
              </View>
            ))}
            {deFora.length ? (
              <View style={{ gap: 6 }}>
                <Text style={{ color: colors.muted }}>
                  Não parecem alimento e ficam de fora:
                </Text>
                {deFora.map((item) => (
                  <View
                    key={item.id}
                    style={{
                      flexDirection: "row",
                      alignItems: "center",
                      gap: 8,
                    }}
                  >
                    <Text style={{ flex: 1, color: colors.muted }}>
                      {item.descricao}
                    </Text>
                    <Pressable
                      accessibilityRole="button"
                      accessibilityLabel={`Incluir ${item.descricao} mesmo assim`}
                      disabled={ocupada}
                      onPress={() => incluir(item.id)}
                      style={{ padding: 8 }}
                    >
                      <Text style={{ color: colors.text, fontWeight: "600" }}>
                        Incluir
                      </Text>
                    </Pressable>
                  </View>
                ))}
              </View>
            ) : null}
          </ScrollView>

          {erroValidacao || erro ? (
            <Text style={{ color: colors.danger }}>
              {erroValidacao || erro}
            </Text>
          ) : null}

          <AppButton
            title={confirmando ? "Concluindo..." : "Concluir"}
            disabled={ocupada || temCamposPendentes}
            onPress={() => void concluir()}
          />
          <AppButton
            title={cancelando ? "Cancelando..." : "Cancelar"}
            variant="secondary"
            disabled={ocupada}
            onPress={onCancelar}
          />
        </View>
      </View>
    </Modal>
  );
}

const inputStyle = {
  borderWidth: 1,
  borderColor: colors.border,
  borderRadius: 8,
  padding: 10,
  color: colors.text,
  backgroundColor: colors.surface,
};
