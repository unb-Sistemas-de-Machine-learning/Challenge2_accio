import { router, useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { RefreshControl, ScrollView, View } from "react-native";
import Aviso from "../../components/Aviso";
import Botao from "../../components/Botao";
import Carregando from "../../components/Carregando";
import EstadoVazio from "../../components/EstadoVazio";
import Folha from "../../components/Folha";
import Tela from "../../components/Tela";
import Texto from "../../components/Texto";
import ProdutoForm from "../../features/despensa/components/ProdutoForm";
import ProdutoLista from "../../features/despensa/components/ProdutoLista";
import { useDespensa } from "../../features/despensa/hooks/useDespensa";
import { DadosProduto, Produto } from "../../features/despensa/types";
import { useTheme } from "../../theme";

type Formulario = { produto?: Produto } | null;

export default function DespensaPage() {
  const { colors, spacing } = useTheme();
  const despensa = useDespensa();
  const { carregar, produtos } = despensa;
  const [formulario, setFormulario] = useState<Formulario>(null);
  const [paraExcluir, setParaExcluir] = useState<Produto | null>(null);

  useFocusEffect(
    useCallback(() => {
      void carregar();
    }, [carregar]),
  );

  function abrirFormulario(produto?: Produto) {
    despensa.limparErro();
    setFormulario({ produto });
  }

  async function salvar(dados: DadosProduto): Promise<boolean> {
    const salvo = formulario?.produto
      ? await despensa.atualizar(formulario.produto.id, dados)
      : await despensa.adicionar(dados);
    if (salvo) setFormulario(null);
    return salvo;
  }

  async function excluir(produto: Produto) {
    if (await despensa.remover(produto)) setParaExcluir(null);
  }

  return (
    <>
      <Tela
        titulo="Sua despensa"
        apoio={
          produtos.length
            ? `${produtos.length} ${produtos.length === 1 ? "item" : "itens"} em casa`
            : undefined
        }
        desenho="cenoura"
        tinta="oliva"
        atualizacao={
          <RefreshControl
            refreshing={despensa.carregando && produtos.length > 0}
            onRefresh={() => void carregar()}
            tintColor={colors.action}
          />
        }
      >
        {despensa.resultado ? (
          <Aviso tom="success" texto={despensa.resultado} numeroDeLinhas={1} />
        ) : null}
        {despensa.erro && !formulario && !paraExcluir ? (
          <Aviso
            tom="danger"
            titulo="Não deu para atualizar sua despensa"
            texto={despensa.erro}
            acao={{ titulo: "Tentar de novo", onPress: () => void carregar() }}
          />
        ) : null}

        {produtos.length ? (
          <>
            <Botao
              titulo="Adicionar item"
              icone="plus"
              variante="secundario"
              onPress={() => abrirFormulario()}
            />
            <ProdutoLista
              produtos={produtos}
              onEditar={abrirFormulario}
              onPedirExclusao={(produto) => {
                despensa.limparErro();
                setParaExcluir(produto);
              }}
            />
          </>
        ) : despensa.carregando ? (
          <Carregando texto="Abrindo sua despensa." />
        ) : despensa.erro ? null : (
          <EstadoVazio
            desenho="notaComIngredientes"
            titulo="Sua despensa ainda está vazia"
            texto="Fotografe a nota da próxima compra. A VIMA lê os itens e você confere antes de salvar."
          >
            <Botao
              titulo="Enviar uma nota"
              icone="camera"
              onPress={() => router.navigate("./nota")}
            />
            <Botao
              titulo="Adicionar item"
              icone="plus"
              variante="secundario"
              onPress={() => abrirFormulario()}
            />
          </EstadoVazio>
        )}
      </Tela>

      {formulario ? (
        <Folha
          titulo={formulario.produto ? "Editar item" : "Adicionar item"}
          bloqueada={despensa.salvando}
          onFechar={() => {
            despensa.limparErro();
            setFormulario(null);
          }}
        >
          <ScrollView keyboardShouldPersistTaps="handled">
            <ProdutoForm
              produto={formulario.produto}
              salvando={despensa.salvando}
              erro={despensa.erro}
              onSalvar={salvar}
            />
          </ScrollView>
        </Folha>
      ) : null}

      {paraExcluir ? (
        <Folha
          titulo="Excluir item"
          bloqueada={despensa.excluindoId !== null}
          onFechar={() => setParaExcluir(null)}
        >
          <View style={{ gap: spacing.sm }}>
            <Texto>Posso tirar {paraExcluir.nome} da sua despensa?</Texto>
            {despensa.erro ? <Aviso tom="danger" texto={despensa.erro} /> : null}
            <Botao
              titulo="Excluir"
              icone="trash-2"
              variante="perigo"
              carregando={despensa.excluindoId !== null}
              onPress={() => void excluir(paraExcluir)}
            />
            <Botao
              titulo="Manter na despensa"
              variante="secundario"
              desabilitado={despensa.excluindoId !== null}
              onPress={() => setParaExcluir(null)}
            />
          </View>
        </Folha>
      ) : null}
    </>
  );
}
