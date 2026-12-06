import { useState } from "react";
import { Pressable, Text, TextInput, View } from "react-native";
import AppButton from "../../../components/AppButton";
import { colors } from "../../../theme/colors";
import { DadosProduto, Produto, UNIDADES, Unidade } from "../types";

type Props = {
  produto?: Produto;
  salvando: boolean;
  erro: string;
  onSalvar: (dados: DadosProduto) => Promise<boolean>;
  onCancelar: () => void;
};

export default function ProdutoForm({
  produto,
  salvando,
  erro,
  onSalvar,
  onCancelar,
}: Props) {
  const [nome, setNome] = useState(produto?.nome ?? "");
  const [nomeTbca, setNomeTbca] = useState(produto?.nome_tbca ?? "");
  const [quantidade, setQuantidade] = useState(
    produto ? String(produto.quantidade) : "",
  );
  const [unidade, setUnidade] = useState<Unidade>(produto?.unidade ?? "UN");
  const [erroValidacao, setErroValidacao] = useState("");

  async function salvar() {
    const nomeLimpo = nome.trim();
    const quantidadeNumerica = Number(quantidade.replace(",", "."));

    if (!nomeLimpo) {
      setErroValidacao("Informe o nome do produto.");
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
    <View style={{ gap: 10 }}>
      <Text>Nome</Text>
      <TextInput
        value={nome}
        onChangeText={setNome}
        placeholder="Ex.: leite"
        placeholderTextColor={colors.muted}
        accessibilityLabel={produto ? "Editar nome do produto" : "Nome do produto"}
        style={inputStyle}
      />
      <Text>Nome correspondente na TBCA (opcional)</Text>
      <TextInput
        value={nomeTbca}
        onChangeText={setNomeTbca}
        placeholder="Ex.: Leite, de vaca, integral"
        placeholderTextColor={colors.muted}
        accessibilityLabel={
          produto ? "Editar nome do produto na TBCA" : "Nome do produto na TBCA"
        }
        style={inputStyle}
      />
      <Text>Quantidade</Text>
      <TextInput
        value={quantidade}
        onChangeText={setQuantidade}
        keyboardType="decimal-pad"
        placeholder="Ex.: 1"
        placeholderTextColor={colors.muted}
        accessibilityLabel={
          produto ? "Editar quantidade do produto" : "Quantidade do produto"
        }
        style={inputStyle}
      />
      <Text>Unidade</Text>
      <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>
        {UNIDADES.map((opcao) => (
          <Pressable
            key={opcao}
            accessibilityRole="button"
            accessibilityState={{ selected: unidade === opcao }}
            onPress={() => setUnidade(opcao)}
            style={{
              borderWidth: 1,
              borderColor: unidade === opcao ? colors.primary : colors.border,
              backgroundColor:
                unidade === opcao ? colors.primarySoft : colors.surface,
              borderRadius: 8,
              paddingHorizontal: 10,
              paddingVertical: 8,
            }}
          >
            <Text style={{ color: colors.text }}>{opcao}</Text>
          </Pressable>
        ))}
      </View>
      {erroValidacao || erro ? (
        <Text style={{ color: colors.danger }}>{erroValidacao || erro}</Text>
      ) : null}
      <AppButton
        title={salvando ? "Salvando..." : produto ? "Salvar alterações" : "Adicionar produto"}
        onPress={() => void salvar()}
        disabled={salvando}
      />
      <AppButton
        title="Voltar para a lista"
        onPress={onCancelar}
        disabled={salvando}
        variant="secondary"
      />
    </View>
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
