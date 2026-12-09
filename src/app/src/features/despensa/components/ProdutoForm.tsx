import { useState } from "react";
import { View } from "react-native";
import Aviso from "../../../components/Aviso";
import Botao from "../../../components/Botao";
import Campo from "../../../components/Campo";
import Chip from "../../../components/Chip";
import Texto from "../../../components/Texto";
import { useTheme } from "../../../theme";
import { DadosProduto, Produto, UNIDADES, Unidade } from "../types";

type Props = {
  produto?: Produto;
  salvando: boolean;
  erro: string;
  onSalvar: (dados: DadosProduto) => Promise<boolean>;
};

export default function ProdutoForm({ produto, salvando, erro, onSalvar }: Props) {
  const { spacing } = useTheme();
  const [nome, setNome] = useState(produto?.nome ?? "");
  const [nomeTbca, setNomeTbca] = useState(produto?.nome_tbca ?? "");
  const [quantidade, setQuantidade] = useState(
    produto ? String(produto.quantidade).replace(".", ",") : "",
  );
  const [unidade, setUnidade] = useState<Unidade>(produto?.unidade ?? "UN");
  const [erroValidacao, setErroValidacao] = useState("");

  async function salvar() {
    const nomeLimpo = nome.trim();
    const quantidadeNumerica = Number(quantidade.replace(",", "."));

    if (!nomeLimpo) {
      setErroValidacao("Informe o nome do item.");
      return;
    }
    if (!Number.isFinite(quantidadeNumerica) || quantidadeNumerica <= 0) {
      setErroValidacao("Informe uma quantidade maior que zero.");
      return;
    }

    setErroValidacao("");
    await onSalvar({
      nome: nomeLimpo,
      nome_tbca: nomeTbca.trim() || null,
      quantidade: quantidadeNumerica,
      unidade,
    });
  }

  return (
    <View style={{ gap: spacing.md }}>
      <Campo rotulo="Nome" value={nome} onChangeText={setNome} placeholder="Ex.: leite" />
      <Campo
        rotulo="Quantidade"
        value={quantidade}
        onChangeText={setQuantidade}
        keyboardType="decimal-pad"
        placeholder="Ex.: 1"
      />
      <View style={{ gap: spacing.xxs }}>
        <Texto variante="bodyStrong">Unidade</Texto>
        <View style={{ flexDirection: "row", flexWrap: "wrap", gap: spacing.xs }}>
          {UNIDADES.map((opcao) => (
            <Chip
              key={opcao}
              titulo={opcao}
              selecionado={unidade === opcao}
              onPress={() => setUnidade(opcao)}
            />
          ))}
        </View>
      </View>
      <Campo
        rotulo="Nome na tabela de alimentos (opcional)"
        value={nomeTbca}
        onChangeText={setNomeTbca}
        placeholder="Ex.: Leite, de vaca, integral"
      />
      {erroValidacao || erro ? (
        <Aviso tom="danger" texto={erroValidacao || erro} />
      ) : null}
      <Botao
        titulo={produto ? "Salvar alterações" : "Adicionar à despensa"}
        carregando={salvando}
        onPress={() => void salvar()}
      />
    </View>
  );
}
