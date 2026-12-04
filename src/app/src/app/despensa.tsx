import { useState } from "react";
import { ScrollView, Text, View } from "react-native";
import AppButton from "../components/AppButton";
import DespensaModal, {
  VisaoDespensa,
} from "../features/despensa/components/DespensaModal";
import { useDespensa } from "../features/despensa/hooks/useDespensa";
import { DadosProduto, Produto } from "../features/despensa/types";
import { colors } from "../theme/colors";

export default function DespensaPage() {
  const despensa = useDespensa();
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

  return (
    <>
      <ScrollView contentContainerStyle={{ padding: 20, gap: 12 }}>
        <AppButton title="GET /despensa" onPress={abrirLista} />
        <AppButton
          title="POST /despensa/itens"
          onPress={abrirFormularioDeAdicao}
          variant="secondary"
        />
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
    </>
  );
}
