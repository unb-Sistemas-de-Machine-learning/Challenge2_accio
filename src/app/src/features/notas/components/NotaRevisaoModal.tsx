import { useState } from "react";
import { ScrollView, View } from "react-native";
import Aviso from "../../../components/Aviso";
import Botao from "../../../components/Botao";
import BotaoIcone from "../../../components/BotaoIcone";
import Campo from "../../../components/Campo";
import Chip from "../../../components/Chip";
import Folha from "../../../components/Folha";
import Selo from "../../../components/Selo";
import Texto from "../../../components/Texto";
import { useTheme } from "../../../theme";
import { UNIDADES } from "../../despensa/types";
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
  const { colors, radii, sizes, spacing } = useTheme();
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

  function remover(id: number) {
    setItens((atuais) => atuais.filter((atual) => atual.id !== id));
    setErroValidacao("");
  }

  const tituloDeConcluir =
    incluidos.length === 0
      ? "Concluir sem adicionar itens"
      : `Adicionar ${incluidos.length} ${incluidos.length === 1 ? "item" : "itens"} à despensa`;

  return (
    <Folha
      titulo="Confira os itens"
      bloqueada={ocupada}
      fecharAoTocarFora={false}
      onFechar={onCancelar}
    >
      <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={{ gap: spacing.sm }}>
        <Texto variante="support" tom="textSecondary">
          Nada entra na despensa antes de você confirmar.
        </Texto>
        {rascunho.repetida ? (
          <Aviso tom="info" texto="Esta nota já foi enviada. Você está revisando o mesmo rascunho." />
        ) : null}
        {naoPareceDeMercado ? (
          <Aviso
            tom="warning"
            texto="Esta nota não parece de supermercado. Confira antes de adicionar ou cancele."
          />
        ) : null}
        {incluidos.length === 0 ? (
          <Texto tom="textSecondary">Nenhum item será adicionado à despensa.</Texto>
        ) : null}
        {incluidos.map((item, indice) => {
          const pendente = !item.descricao.trim() || !quantidadeValida(item.quantidade);
          return (
            <View
              key={item.id}
              style={{
                gap: spacing.xs,
                padding: spacing.sm,
                borderRadius: radii.card,
                borderWidth: sizes.hairline,
                borderColor: pendente ? colors.warning.fg : colors.divider,
                backgroundColor: colors.surface,
              }}
            >
              <View style={{ flexDirection: "row", alignItems: "center", gap: spacing.xs }}>
                <View style={{ flex: 1, gap: spacing.xxs }}>
                  <Texto variante="receipt">{item.descricao || `Item ${indice + 1}`}</Texto>
                  {pendente ? (
                    <Selo tom="warning" titulo="Falta completar" />
                  ) : (
                    <Texto variante="receipt" tom="textSecondary">
                      {item.quantidade} {item.unidade}
                    </Texto>
                  )}
                </View>
                <BotaoIcone
                  icone={item.editando ? "check" : "edit-2"}
                  accessibilityLabel={
                    item.editando
                      ? `Finalizar edição do item ${indice + 1}`
                      : `Editar item ${indice + 1}`
                  }
                  desabilitado={ocupada}
                  onPress={() => alternarEdicao(item.id)}
                />
                <BotaoIcone
                  icone="trash-2"
                  accessibilityLabel={`Remover item ${indice + 1}`}
                  desabilitado={ocupada}
                  onPress={() => remover(item.id)}
                />
              </View>
              {item.completarNome || item.editando ? (
                <Campo
                  value={item.descricao}
                  onChangeText={(valor) => atualizarItem(item.id, "descricao", valor)}
                  placeholder="Nome do item"
                  accessibilityLabel={`Nome do item ${indice + 1}`}
                  editable={!ocupada}
                />
              ) : null}
              {item.completarQuantidade || item.editando ? (
                <Campo
                  value={item.quantidade}
                  onChangeText={(valor) => atualizarItem(item.id, "quantidade", valor)}
                  keyboardType="decimal-pad"
                  placeholder={`Quantidade em ${item.unidade}`}
                  accessibilityLabel={`Quantidade do item ${indice + 1}`}
                  editable={!ocupada}
                />
              ) : null}
              {item.editando ? (
                <View style={{ flexDirection: "row", flexWrap: "wrap", gap: spacing.xs }}>
                  {UNIDADES.map((unidade) => (
                    <Chip
                      key={unidade}
                      titulo={unidade}
                      accessibilityLabel={`Unidade ${unidade}`}
                      selecionado={item.unidade === unidade}
                      desabilitado={ocupada}
                      onPress={() => atualizarUnidade(item.id, unidade)}
                    />
                  ))}
                </View>
              ) : null}
            </View>
          );
        })}
        {deFora.length ? (
          <View style={{ gap: spacing.xxs }}>
            <Texto variante="section">Ficam de fora</Texto>
            <Texto variante="support" tom="textSecondary">
              Não parecem alimento.
            </Texto>
            {deFora.map((item) => (
              <View
                key={item.id}
                style={{ flexDirection: "row", alignItems: "center", gap: spacing.xs }}
              >
                <Texto variante="receipt" tom="textSecondary" style={{ flex: 1 }}>
                  {item.descricao}
                </Texto>
                <Botao
                  titulo="Incluir"
                  variante="terciario"
                  accessibilityLabel={`Incluir ${item.descricao} mesmo assim`}
                  desabilitado={ocupada}
                  onPress={() => incluir(item.id)}
                />
              </View>
            ))}
          </View>
        ) : null}
      </ScrollView>

      {erroValidacao || erro ? <Aviso tom="danger" texto={erroValidacao || erro} /> : null}

      <View style={{ gap: spacing.xs }}>
        <Botao
          titulo={tituloDeConcluir}
          carregando={confirmando}
          desabilitado={ocupada || temCamposPendentes}
          onPress={() => void concluir()}
        />
        <Botao
          titulo="Cancelar"
          variante="secundario"
          carregando={cancelando}
          desabilitado={ocupada}
          onPress={onCancelar}
        />
      </View>
    </Folha>
  );
}
