import { Modal, Pressable, ScrollView, Text, View } from "react-native";
import { colors } from "../../../theme/colors";
import ProdutoForm from "./ProdutoForm";
import ProdutoLista from "./ProdutoLista";
import { DadosProduto, Produto } from "../types";

export type VisaoDespensa = "lista" | "adicionar" | "editar";

type Props = {
  visivel: boolean;
  visao: VisaoDespensa;
  produtos: Produto[];
  produtoEmEdicao: Produto | null;
  itemParaExcluir: Produto | null;
  carregando: boolean;
  salvando: boolean;
  excluindoId: number | null;
  erro: string;
  onFechar: () => void;
  onSalvar: (dados: DadosProduto) => Promise<boolean>;
  onCancelarFormulario: () => void;
  onEditar: (produto: Produto) => void;
  onPedirExclusao: (produto: Produto) => void;
  onCancelarExclusao: () => void;
  onConfirmarExclusao: (produto: Produto) => void;
  onAtualizar: () => void;
};

export default function DespensaModal({
  visivel,
  visao,
  produtos,
  produtoEmEdicao,
  itemParaExcluir,
  carregando,
  salvando,
  excluindoId,
  erro,
  onFechar,
  onSalvar,
  onCancelarFormulario,
  onEditar,
  onPedirExclusao,
  onCancelarExclusao,
  onConfirmarExclusao,
  onAtualizar,
}: Props) {
  const titulo =
    visao === "editar"
      ? "Editar produto"
      : visao === "adicionar"
        ? "Adicionar produto"
        : "Produtos da despensa";

  return (
    <Modal
      visible={visivel}
      transparent
      animationType="slide"
      onRequestClose={onFechar}
    >
      <View
        style={{
          flex: 1,
          justifyContent: "center",
          padding: 20,
        }}
      >
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Fechar modal da despensa"
          onPress={onFechar}
          style={{
            position: "absolute",
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            zIndex: 0,
            backgroundColor: colors.overlay,
          }}
        />
        <View
          style={{
            position: "relative",
            zIndex: 1,
            maxHeight: "85%",
            borderRadius: 12,
            backgroundColor: colors.surface,
            padding: 20,
            gap: 12,
          }}
        >
          <View
            style={{
              flexDirection: "row",
              justifyContent: "space-between",
              alignItems: "center",
            }}
          >
            <Text
              style={{ color: colors.text, fontSize: 20, fontWeight: "bold" }}
            >
              {titulo}
            </Text>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Fechar lista da despensa"
              onPress={onFechar}
            >
              <Text style={{ color: colors.text, fontSize: 24 }}>×</Text>
            </Pressable>
          </View>

          {visao === "lista" ? (
            <ProdutoLista
              produtos={produtos}
              carregando={carregando}
              excluindoId={excluindoId}
              erro={erro}
              itemParaExcluir={itemParaExcluir}
              onEditar={onEditar}
              onPedirExclusao={onPedirExclusao}
              onCancelarExclusao={onCancelarExclusao}
              onConfirmarExclusao={onConfirmarExclusao}
              onAtualizar={onAtualizar}
            />
          ) : (
            <ScrollView keyboardShouldPersistTaps="handled">
              <ProdutoForm
                key={`${visao}-${produtoEmEdicao?.id ?? "novo"}`}
                produto={visao === "editar" ? produtoEmEdicao ?? undefined : undefined}
                salvando={salvando}
                erro={erro}
                onSalvar={onSalvar}
                onCancelar={onCancelarFormulario}
              />
            </ScrollView>
          )}
        </View>
      </View>
    </Modal>
  );
}
