import { router, useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { View } from "react-native";
import Aviso from "../../../components/Aviso";
import Botao from "../../../components/Botao";
import Carregando from "../../../components/Carregando";
import EstadoVazio from "../../../components/EstadoVazio";
import Tela from "../../../components/Tela";
import { useAutenticacao } from "../../../auth/ContextoAutenticacao";
import CartaoDeReceita from "../../../features/receitas/components/CartaoDeReceita";
import { abrirPreparo } from "../../../features/receitas/navigation";
import { buscarUltimasReceitas } from "../../../features/receitas/api";
import type { UtilizacaoDeReceita } from "../../../features/receitas/types";
import { useTheme } from "../../../theme";
import { mensagemDeFalha } from "../../../api/cliente";

export default function UltimasReceitasPage() {
  const { token, invalidarSessao } = useAutenticacao();
  const { spacing } = useTheme();
  const [usos, setUsos] = useState<UtilizacaoDeReceita[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState("");

  const carregar = useCallback(async () => {
    setCarregando(true);
    setErro("");
    try {
      setUsos(await buscarUltimasReceitas({ token, invalidarSessao }));
    } catch (falha) {
      setErro(mensagemDeFalha(falha, "Não foi possível carregar o histórico."));
    } finally {
      setCarregando(false);
    }
  }, [invalidarSessao, token]);

  useFocusEffect(
    useCallback(() => {
      void carregar();
    }, [carregar]),
  );

  return (
    <Tela
      titulo="Últimas receitas"
      apoio="As sete receitas que você iniciou mais recentemente."
      desenho="tomate"
      tinta="tomate"
    >
      <Botao titulo="Voltar às receitas" variante="terciario" onPress={() => router.back()} />
      {erro ? (
        <Aviso
          tom="danger"
          titulo="Não deu para abrir suas últimas receitas"
          texto={erro}
          acao={{ titulo: "Tentar de novo", onPress: () => void carregar() }}
        />
      ) : null}
      {carregando ? (
        <Carregando texto="Carregando suas últimas receitas." />
      ) : usos.length ? (
        <View style={{ gap: spacing.sm }}>
          {usos.map((uso) => (
            <View key={uso.id} style={{ gap: spacing.xxs }}>
              <CartaoDeReceita
                receita={uso.receita}
                mostrarNutricao={uso.mostrar_nutricao}
                dataHora={new Date(uso.usada_em)}
                onPress={() => abrirPreparo(uso, true)}
              />
            </View>
          ))}
        </View>
      ) : !erro ? (
        <EstadoVazio
          desenho="notaComIngredientes"
          titulo="Nenhuma receita iniciada ainda"
          texto="Quando tocar em FAZER em uma receita, ela aparecerá aqui."
        >
          <Botao
            titulo="Buscar receitas"
            onPress={() => router.navigate("/receitas")}
            icone="book-open"
          />
        </EstadoVazio>
      ) : null}
    </Tela>
  );
}
