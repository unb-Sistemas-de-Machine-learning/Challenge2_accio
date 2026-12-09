import Feather from "@expo/vector-icons/Feather";
import { Pressable, View } from "react-native";
import Aviso from "../../../components/Aviso";
import Botao from "../../../components/Botao";
import Campo from "../../../components/Campo";
import Carregando from "../../../components/Carregando";
import Chip from "../../../components/Chip";
import Tela from "../../../components/Tela";
import Texto from "../../../components/Texto";
import { useTheme } from "../../../theme";
import { APARENCIAS, definirAparencia, useAparencia } from "../../../theme/aparencia";
import AvisoDeCuidado from "../../receitas/components/AvisoDeCuidado";

const MODOS = [
  { valor: "pratico", titulo: "Prático", texto: "Tempo e ingredientes, sem números." },
  {
    valor: "nutricao",
    titulo: "Nutrição",
    texto: "Mostra calorias e nutrientes, sempre como estimativa.",
  },
] as const;

type Props = {
  email: string;
  perfil: "pratico" | "nutricao";
  setPerfil: (valor: "pratico" | "nutricao") => void;
  aversoesAlergias: string;
  setAversoesAlergias: (valor: string) => void;
  preferencias: string;
  setPreferencias: (valor: string) => void;
  carregando: boolean;
  carregado: boolean;
  onTentarCarregar: () => void;
  salvando: boolean;
  saindo: boolean;
  erro: string;
  resultado: string;
  erroSessao: string;
  onSalvar: () => void;
  onSair: () => void;
};

export default function PerfilForm({
  email,
  perfil,
  setPerfil,
  aversoesAlergias,
  setAversoesAlergias,
  preferencias,
  setPreferencias,
  carregando,
  carregado,
  onTentarCarregar,
  salvando,
  saindo,
  erro,
  resultado,
  erroSessao,
  onSalvar,
  onSair,
}: Props) {
  const { colors, radii, sizes, spacing } = useTheme();
  const aparencia = useAparencia();

  return (
    <Tela titulo="Seu perfil" apoio={email} desenho="pao" tinta="neutro">
      {carregando ? (
        <Carregando texto="Abrindo suas preferências." />
      ) : !carregado ? (
        <>
          <Aviso
            tom="danger"
            titulo="Não deu para abrir suas preferências"
            texto={erro || "Suas preferências continuam salvas. Tente de novo em instantes."}
            acao={{ titulo: "Tentar de novo", onPress: onTentarCarregar }}
          />
        </>
      ) : (
        <>
          <View accessibilityRole="radiogroup" style={{ gap: spacing.xs }}>
            <Texto variante="section">Como você quer ver as receitas</Texto>
            {MODOS.map((modo) => {
              const selecionado = perfil === modo.valor;
              return (
                <Pressable
                  key={modo.valor}
                  accessibilityRole="radio"
                  accessibilityState={{ checked: selecionado }}
                  onPress={() => setPerfil(modo.valor)}
                  style={{
                    flexDirection: "row",
                    alignItems: "center",
                    gap: spacing.sm,
                    padding: spacing.sm,
                    borderRadius: radii.control,
                    borderWidth: sizes.hairline,
                    borderColor: selecionado ? colors.action : colors.border,
                    backgroundColor: selecionado ? colors.surfaceMuted : colors.surface,
                  }}
                >
                  <Feather
                    name={selecionado ? "check-circle" : "circle"}
                    size={sizes.iconLg}
                    color={selecionado ? colors.action : colors.textSecondary}
                  />
                  <View style={{ flex: 1 }}>
                    <Texto variante="bodyStrong">{modo.titulo}</Texto>
                    <Texto variante="support" tom="textSecondary">
                      {modo.texto}
                    </Texto>
                  </View>
                </Pressable>
              );
            })}
          </View>

          <Campo
            rotulo="Alergias e o que você evita"
            value={aversoesAlergias}
            onChangeText={setAversoesAlergias}
            placeholder="Ex.: amendoim, camarão, coentro"
            multiline
          />
          <Campo
            rotulo="Preferências"
            value={preferencias}
            onChangeText={setPreferencias}
            placeholder="Ex.: vegetariano, comida apimentada"
            multiline
          />

          {erro ? (
            <Aviso tom="danger" titulo="Não deu para salvar" texto={erro} />
          ) : null}
          {resultado ? <Aviso tom="success" texto={resultado} /> : null}
          <Botao titulo="Salvar preferências" carregando={salvando} onPress={onSalvar} />
        </>
      )}

      <View style={{ gap: spacing.xs }}>
        <Texto variante="section">Aparência</Texto>
        <View style={{ flexDirection: "row", flexWrap: "wrap", gap: spacing.xs }}>
          {APARENCIAS.map((opcao) => (
            <Chip
              key={opcao.valor}
              titulo={opcao.titulo}
              selecionado={aparencia === opcao.valor}
              onPress={() => definirAparencia(opcao.valor)}
            />
          ))}
        </View>
      </View>

      <AvisoDeCuidado />
      {erroSessao ? <Aviso tom="danger" texto={erroSessao} /> : null}
      <Botao
        titulo="Sair da conta"
        icone="log-out"
        variante="secundario"
        carregando={saindo}
        onPress={onSair}
      />
    </Tela>
  );
}
