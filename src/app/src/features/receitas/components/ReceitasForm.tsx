import { View } from "react-native";
import Aviso from "../../../components/Aviso";
import Botao from "../../../components/Botao";
import Campo from "../../../components/Campo";
import Carregando from "../../../components/Carregando";
import Chip from "../../../components/Chip";
import Tela from "../../../components/Tela";
import Texto from "../../../components/Texto";
import { useTheme } from "../../../theme";
import { DIFICULDADES } from "../types";
import type { Dificuldade } from "../types";

type Props = {
  produtos: string;
  setProdutos: (valor: string) => void;
  dificuldade: Dificuldade;
  setDificuldade: (valor: Dificuldade) => void;
  tempoPreparo: string;
  setTempoPreparo: (valor: string) => void;
  quantidadePratos: string;
  setQuantidadePratos: (valor: string) => void;
  criteriosNutricionais: string;
  setCriteriosNutricionais: (valor: string) => void;
  orientacoesAdicionais: string;
  setOrientacoesAdicionais: (valor: string) => void;
  erro: string;
  buscando: boolean;
  onPrepararPedido: () => void;
  onVerUltimas: () => void;
};

export default function ReceitasForm({
  produtos,
  setProdutos,
  dificuldade,
  setDificuldade,
  tempoPreparo,
  setTempoPreparo,
  quantidadePratos,
  setQuantidadePratos,
  criteriosNutricionais,
  setCriteriosNutricionais,
  orientacoesAdicionais,
  setOrientacoesAdicionais,
  erro,
  buscando,
  onPrepararPedido,
  onVerUltimas,
}: Props) {
  const { spacing } = useTheme();

  return (
    <Tela
      titulo="O que tem pra hoje?"
      apoio="Diga o que você quer usar. A VIMA sugere com o que há em casa."
      desenho="tomate"
      tinta="tomate"
    >
      <Botao
        titulo="Últimas receitas"
        icone="clock"
        variante="secundario"
        onPress={onVerUltimas}
      />
      <Campo
        rotulo="Quero usar (opcional)"
        value={produtos}
        onChangeText={setProdutos}
        placeholder="Ex.: arroz, ovos, tomate"
      />
      <View style={{ gap: spacing.xxs }}>
        <Texto variante="bodyStrong">Dificuldade</Texto>
        <View style={{ flexDirection: "row", flexWrap: "wrap", gap: spacing.xs }}>
          {DIFICULDADES.map((opcao) => (
            <Chip
              key={opcao.valor}
              titulo={opcao.titulo}
              selecionado={dificuldade === opcao.valor}
              onPress={() => setDificuldade(opcao.valor)}
            />
          ))}
        </View>
      </View>
      <Campo
        rotulo="Tempo máximo (minutos)"
        value={tempoPreparo}
        onChangeText={setTempoPreparo}
        keyboardType="number-pad"
      />
      <Campo
        rotulo="Porções"
        value={quantidadePratos}
        onChangeText={setQuantidadePratos}
        keyboardType="number-pad"
      />
      <Campo
        rotulo="Critérios nutricionais (opcional)"
        value={criteriosNutricionais}
        onChangeText={setCriteriosNutricionais}
        placeholder="Ex.: mais proteína, pouco açúcar"
        multiline
      />
      <Campo
        rotulo="Algo mais? (opcional)"
        value={orientacoesAdicionais}
        onChangeText={setOrientacoesAdicionais}
        placeholder="Ex.: sem forno, econômico"
        multiline
      />
      {erro ? <Aviso tom="danger" texto={erro} /> : null}
      {buscando ? <Carregando texto="Estou procurando receitas. Pode levar um minuto." /> : null}
      <Botao titulo="Sugerir receita" desabilitado={buscando} onPress={onPrepararPedido} />
    </Tela>
  );
}
