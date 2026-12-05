import FontAwesome from "@expo/vector-icons/FontAwesome";
import { useState } from "react";
import { ScrollView, Text, View } from "react-native";
import AppButton from "../components/AppButton";
import DespensaModal, {
  VisaoDespensa,
} from "../features/despensa/components/DespensaModal";
import { useDespensa } from "../features/despensa/hooks/useDespensa";
import { DadosProduto, Produto } from "../features/despensa/types";
import NotaRevisaoModal from "../features/notas/components/NotaRevisaoModal";
import NotasAcoes from "../features/notas/components/NotasAcoes";
import { useEnvioNota } from "../features/notas/hooks/useEnvioNota";
import type { ItemConfirmacaoNota } from "../features/notas/types";
import { colors } from "../theme/colors";

export default function DespensaPage() {
  const despensa = useDespensa();
  const notas = useEnvioNota();
  const [modalAberto, setModalAberto] = useState(false);
  const [visao, setVisao] = useState<VisaoDespensa>("lista");
  const [produtoEmEdicao, setProdutoEmEdicao] = useState<Produto | null>(null);
  const [itemParaExcluir, setItemParaExcluir] = useState<Produto | null>(null);

  function abrirLista() {
    setVisao("lista");
    setProdutoEmEdicao(null);
    setItemParaExcluir(null);
    setModalAberto(true);
    void despensa.carregar();
  }

  function abrirFormularioDeAdicao() {
    despensa.limparErro();
    setVisao("adicionar");
    setProdutoEmEdicao(null);
    setItemParaExcluir(null);
    setModalAberto(true);
  }

  function fecharModal() {
    setModalAberto(false);
    setVisao("lista");
    setProdutoEmEdicao(null);
    setItemParaExcluir(null);
  }

  function editarProduto(produto: Produto) {
    despensa.limparErro();
    setProdutoEmEdicao(produto);
    setItemParaExcluir(null);
    setVisao("editar");
  }

  async function salvarProduto(dados: DadosProduto): Promise<boolean> {
    const salvo =
      visao === "editar" && produtoEmEdicao
        ? await despensa.atualizar(produtoEmEdicao.id, dados)
        : await despensa.adicionar(dados);

    if (salvo) {
      setVisao("lista");
      setProdutoEmEdicao(null);
    }
    return salvo;
  }

  function cancelarFormulario() {
    despensa.limparErro();
    setVisao("lista");
    setProdutoEmEdicao(null);
  }

  async function removerProduto(produto: Produto) {
    if (await despensa.remover(produto)) {
      setItemParaExcluir(null);
    }
  }

  async function concluirNota(itens: ItemConfirmacaoNota[]): Promise<boolean> {
    const concluida = await notas.concluirNota(itens);
    if (concluida) {
      void despensa.carregar();
    }
    return concluida;
  }

  return (
    <>
      <ScrollView contentContainerStyle={{ padding: 20, gap: 16 }}>
        <View style={cardStyle}>
          <View style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
            <FontAwesome
              name="archive"
              size={22}
              color={colors.primaryPressed}
            />
            <View style={{ flex: 1, gap: 4 }}>
              <Text style={cardTitleStyle}>Exibir armazém</Text>
              <Text style={{ color: colors.muted }}>
                Consulte, edite ou remova os produtos da sua despensa.
              </Text>
            </View>
          </View>
          <AppButton title="Exibir armazém" onPress={abrirLista} />
        </View>

        <View style={cardStyle}>
          <View style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
            <FontAwesome
              name="plus-circle"
              size={22}
              color={colors.primaryPressed}
            />
            <View style={{ flex: 1, gap: 4 }}>
              <Text style={cardTitleStyle}>Adicionar</Text>
              <Text style={{ color: colors.muted }}>
                Inclua um produto manualmente ou use uma nota fiscal.
              </Text>
            </View>
          </View>
          <AppButton
            title="Adicionar manualmente"
            onPress={abrirFormularioDeAdicao}
          />
          <NotasAcoes
            resultado={notas.resultado}
            enviando={notas.enviando}
            onAnexarFoto={() => void notas.escolherFoto("galeria")}
            onTirarFoto={() => void notas.escolherFoto("camera")}
          />
        </View>

        {despensa.resultado ? (
          <View
            style={{
              padding: 12,
              borderRadius: 10,
              backgroundColor: colors.primarySoft,
            }}
          >
            <Text selectable style={{ color: colors.text }}>
              {despensa.resultado}
            </Text>
          </View>
        ) : null}
      </ScrollView>

      <DespensaModal
        visivel={modalAberto}
        visao={visao}
        produtos={despensa.produtos}
        produtoEmEdicao={produtoEmEdicao}
        itemParaExcluir={itemParaExcluir}
        carregando={despensa.carregando}
        salvando={despensa.salvando}
        excluindoId={despensa.excluindoId}
        erro={despensa.erro}
        onFechar={fecharModal}
        onSalvar={salvarProduto}
        onCancelarFormulario={cancelarFormulario}
        onEditar={editarProduto}
        onPedirExclusao={setItemParaExcluir}
        onCancelarExclusao={() => setItemParaExcluir(null)}
        onConfirmarExclusao={(produto) => void removerProduto(produto)}
        onAtualizar={() => void despensa.carregar()}
      />
      {notas.rascunho ? (
        <NotaRevisaoModal
          key={notas.rascunho.nota_id}
          rascunho={notas.rascunho}
          confirmando={notas.confirmando}
          cancelando={notas.cancelando}
          erro={notas.erro}
          onConcluir={concluirNota}
          onCancelar={() => void notas.cancelarNota()}
        />
      ) : null}
    </>
  );
}

const cardStyle = {
  gap: 14,
  padding: 16,
  borderRadius: 12,
  borderWidth: 1,
  borderColor: colors.border,
  borderTopWidth: 4,
  borderTopColor: colors.primary,
  backgroundColor: colors.surface,
};

const cardTitleStyle = {
  color: colors.text,
  fontSize: 18,
  fontWeight: "700" as const,
};
