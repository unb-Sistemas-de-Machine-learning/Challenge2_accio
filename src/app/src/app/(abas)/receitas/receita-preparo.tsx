import Feather from "@expo/vector-icons/Feather";
import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useMemo, useState } from "react";
import { Linking, ScrollView, View } from "react-native";
import Aviso from "../../../components/Aviso";
import Botao from "../../../components/Botao";
import Folha from "../../../components/Folha";
import Tela from "../../../components/Tela";
import Texto from "../../../components/Texto";
import { useAutenticacao } from "../../../auth/ContextoAutenticacao";
import {
  buscarUltimasReceitas,
  descontarIngredientesDaDespensa,
  previsualizarDesconto,
  registrarUsoDaReceita,
} from "../../../features/receitas/api";
import AvisoDeCuidado from "../../../features/receitas/components/AvisoDeCuidado";
import { lerReceitaDaResposta, lerResultadoDeDesconto } from "../../../features/receitas/types";
import type { ReceitaDaResposta, ResultadoDeDesconto } from "../../../features/receitas/types";
import { useTheme } from "../../../theme";
import { mensagemDeFalha } from "../../../api/cliente";
import { textoDePorcoes } from "../../../features/shared/formatar";

function decodificarReceita(valor: string | string[] | undefined): ReceitaDaResposta | null {
  if (typeof valor !== "string") return null;
  try {
    return lerReceitaDaResposta(JSON.parse(valor));
  } catch {
    return null;
  }
}

function decodificarDesconto(
  valor: string | string[] | undefined,
): ResultadoDeDesconto | null {
  if (typeof valor !== "string" || valor === "null") return null;
  try {
    return lerResultadoDeDesconto(JSON.parse(valor));
  } catch {
    return null;
  }
}

function motivoDoIgnorado(motivo: string): string {
  const motivos: Record<string, string> = {
    quantidade_ou_unidade_nao_compativel: "quantidade ou unidade não reconhecida",
    nao_encontrado_na_despensa: "não encontrado na despensa",
    correspondencia_ambigua: "mais de um item pode corresponder",
    unidade_nao_compativel: "unidade incompatível",
    quantidade_insuficiente_na_despensa: "quantidade insuficiente na despensa",
    modo_mock_sem_despensa: "modo de demonstração sem alteração real da despensa",
  };
  return motivos[motivo] ?? "não foi possível confirmar com segurança";
}

export default function ReceitaPreparoPage() {
  const { colors, spacing } = useTheme();
  const { token, invalidarSessao } = useAutenticacao();
  const params = useLocalSearchParams<{
    receita?: string;
    uso_id?: string;
    mostrar_nutricao?: string;
    desconto?: string;
    do_historico?: string;
  }>();
  const receita = useMemo(() => decodificarReceita(params.receita), [params.receita]);
  const usoId = Number(params.uso_id);
  const mostrarNutricao = params.mostrar_nutricao === "true";
  const doHistorico = params.do_historico === "true";
  const descontoSalvo = useMemo(
    () => decodificarDesconto(params.desconto),
    [params.desconto],
  );
  const [erro, setErro] = useState("");
  const [previa, setPrevia] = useState<ResultadoDeDesconto | null>(null);
  const [resultado, setResultado] = useState<ResultadoDeDesconto | null>(descontoSalvo);
  const [previsualizando, setPrevisualizando] = useState(false);
  const [descontando, setDescontando] = useState(false);
  const [carregandoUso, setCarregandoUso] = useState(true);
  const [repetindo, setRepetindo] = useState(false);
  const [erroLink, setErroLink] = useState("");
  const nutricional = receita?.valores_nutricionais;

  async function abrirReceitaOriginal() {
    if (!receita?.link) return;
    try {
      await Linking.openURL(receita.link);
      setErroLink("");
    } catch {
      setErroLink("Não foi possível abrir o link da receita.");
    }
  }

  useFocusEffect(
    useCallback(() => {
      let ativo = true;

      async function carregarDescontoSalvo() {
        setErro("");
        setCarregandoUso(true);
        if (!Number.isSafeInteger(usoId) || usoId <= 0) {
          setErro("Não consegui identificar esta utilização da receita.");
          setCarregandoUso(false);
          return;
        }

        try {
          const usos = await buscarUltimasReceitas({ token, invalidarSessao });
          const uso = usos.find((item) => item.id === usoId);
          if (ativo) setResultado(uso?.desconto ?? descontoSalvo);
        } catch (falha) {
          if (ativo) {
            setErro(
              mensagemDeFalha(falha, "Não foi possível verificar o estado da despensa."),
            );
          }
        } finally {
          if (ativo) setCarregandoUso(false);
        }
      }

      void carregarDescontoSalvo();
      return () => {
        ativo = false;
      };
    }, [descontoSalvo, invalidarSessao, token, usoId]),
  );

  async function prepararDesconto() {
    if (resultado || carregandoUso || previsualizando || descontando) return;
    if (!Number.isSafeInteger(usoId) || usoId <= 0) {
      setErro("Não consegui identificar esta utilização da receita.");
      return;
    }
    setErro("");
    setPrevisualizando(true);
    try {
      setPrevia(await previsualizarDesconto({ token, invalidarSessao }, usoId));
    } catch (falha) {
      setErro(mensagemDeFalha(falha, "Não foi possível conferir os itens."));
    } finally {
      setPrevisualizando(false);
    }
  }

  async function confirmarDesconto() {
    if (resultado || descontando) return;
    setErro("");
    setDescontando(true);
    try {
      const desconto = await descontarIngredientesDaDespensa(
        { token, invalidarSessao },
        usoId,
      );
      setResultado(desconto);
      router.setParams({ desconto: JSON.stringify(desconto) });
      setPrevia(null);
    } catch (falha) {
      setErro(mensagemDeFalha(falha, "Não foi possível atualizar a despensa."));
    } finally {
      setDescontando(false);
    }
  }

  async function fazerNovamente() {
    if (!receita || repetindo) return;
    setErro("");
    setRepetindo(true);
    try {
      const novoUso = await registrarUsoDaReceita(
        { token, invalidarSessao },
        receita,
        mostrarNutricao,
      );
      setResultado(null);
      setPrevia(null);
      router.setParams({
        uso_id: String(novoUso.id),
        desconto: "null",
        do_historico: "false",
      });
    } catch (falha) {
      setErro(
        mensagemDeFalha(falha, "Não foi possível iniciar esta receita novamente."),
      );
    } finally {
      setRepetindo(false);
    }
  }

  if (!receita) {
    return (
      <Tela titulo="Receita indisponível" desenho="tomate" tinta="tomate">
        <Aviso
          tom="danger"
          titulo="Não deu para abrir esta receita"
          texto="Volte para a lista e escolha a receita de novo."
        />
        <Botao titulo="Voltar" variante="secundario" onPress={() => router.back()} />
      </Tela>
    );
  }

  const ingredientes = [
    ...receita.ingredientes_que_tenho.map((item) => ({ ...item, naDespensa: true })),
    ...receita.ingredientes_que_faltam.map((item) => ({ ...item, naDespensa: false })),
  ];

  return (
    <>
      <Tela
        titulo={receita.titulo}
        apoio={`${textoDePorcoes(receita.porcoes)} · ${receita.tempo_preparo_min} min`}
        desenho="tomate"
        tinta="tomate"
      >
        <Botao titulo="Voltar" variante="terciario" onPress={() => router.back()} />
        <Texto>{receita.descricao}</Texto>

        <View style={{ gap: spacing.xxs }}>
          <Texto variante="section">Ingredientes</Texto>
          {ingredientes.map((ingrediente, indice) => (
            <View
              key={`${ingrediente.nome}-${indice}`}
              style={{
                flexDirection: "row",
                alignItems: "flex-start",
                gap: spacing.xs,
                paddingVertical: spacing.xs,
              }}
            >
              <Feather
                name={ingrediente.naDespensa ? "check" : "x"}
                size={18}
                color={ingrediente.naDespensa ? colors.success.fg : colors.danger.fg}
              />
              <View style={{ flex: 1 }}>
                <Texto>{ingrediente.nome}</Texto>
                <Texto variante="support" tom="textSecondary">
                  {ingrediente.naDespensa ? "Na despensa" : "Falta"}
                </Texto>
              </View>
              <Texto
                variante="receipt"
                tom="textSecondary"
                style={{
                  width: "35%",
                  maxWidth: 150,
                  textAlign: "right",
                  flexShrink: 1,
                }}
              >
                {ingrediente.quantidade}
              </Texto>
            </View>
          ))}
        </View>

        <View style={{ gap: spacing.xs }}>
          <Texto variante="section">Modo de preparo</Texto>
          {receita.modo_preparo.map((etapa, indice) => (
            <View key={`${indice}-${etapa}`} style={{ flexDirection: "row", gap: spacing.xs }}>
              <Texto variante="bodyStrong">{indice + 1}.</Texto>
              <Texto style={{ flex: 1 }}>{etapa}</Texto>
            </View>
          ))}
        </View>

        {mostrarNutricao && nutricional ? (
          <View style={{ gap: spacing.xs }}>
            <Texto variante="section">Valores nutricionais estimados por porção</Texto>
            <Texto>
              Calorias: {nutricional.calorias_kcal ?? "não informado"} kcal · Proteínas:{" "}
              {nutricional.proteinas_g ?? "não informado"} g
            </Texto>
            <Texto>
              Carboidratos: {nutricional.carboidratos_g ?? "não informado"} g · Gorduras:{" "}
              {nutricional.gorduras_totais_g ?? "não informado"} g
            </Texto>
            <Texto>
              Fibras: {nutricional.fibras_g ?? "não informado"} g · Açúcares:{" "}
              {nutricional.acucares_g ?? "não informado"} g · Sódio:{" "}
              {nutricional.sodio_mg ?? "não informado"} mg
            </Texto>
            <Texto variante="support" tom="textSecondary">
              Base: tabela TACO (Unicamp). Parte dos valores é estimada por IA e pode errar.
            </Texto>
          </View>
        ) : null}

        {receita.link ? (
          <Botao
            titulo="VER RECEITA ORIGINAL"
            icone="external-link"
            variante="terciario"
            onPress={() => void abrirReceitaOriginal()}
          />
        ) : null}

        {doHistorico ? (
          <Botao
            titulo="FAZER RECEITA NOVAMENTE"
            variante="secundario"
            icone="play"
            carregando={repetindo}
            desabilitado={repetindo}
            onPress={() => void fazerNovamente()}
          />
        ) : (
          <Botao
            titulo={
              resultado
                ? "DESPENSA ATUALIZADA"
                : carregandoUso
                  ? "VERIFICANDO DESPENSA"
                  : "REMOVER INGREDIENTES DA DESPENSA"
            }
            variante="secundario"
            icone={resultado ? "check-circle" : "minus-circle"}
            carregando={carregandoUso || previsualizando}
            desabilitado={Boolean(resultado) || carregandoUso || previsualizando}
            onPress={() => void prepararDesconto()}
          />
        )}
        {resultado ? <ResultadoDoDesconto resultado={resultado} /> : null}
        {erro ? <Aviso tom="danger" texto={erro} /> : null}
        {erroLink ? <Aviso tom="danger" texto={erroLink} /> : null}
        <AvisoDeCuidado />
      </Tela>

      {previa ? (
        <Folha
          titulo="Confirmar desconto"
          bloqueada={descontando}
          onFechar={() => setPrevia(null)}
        >
          <ScrollView contentContainerStyle={{ gap: spacing.md }}>
            <Texto>
              Só os ingredientes compatíveis serão descontados. Itens ignorados permanecem na
              despensa.
            </Texto>
            <ResultadoDoDesconto resultado={previa} />
            {erro ? <Aviso tom="danger" texto={erro} /> : null}
            <Botao
              titulo="Confirmar desconto"
              carregando={descontando}
              desabilitado={descontando}
              onPress={() => void confirmarDesconto()}
            />
          </ScrollView>
        </Folha>
      ) : null}
    </>
  );
}

function ResultadoDoDesconto({ resultado }: { resultado: ResultadoDeDesconto }) {
  const { spacing } = useTheme();
  return (
    <View style={{ gap: spacing.xs }}>
      <Texto variante="section">
        {resultado.descontados.length
          ? "Ingredientes que serão descontados"
          : "Nenhum ingrediente foi descontado"}
      </Texto>
      {resultado.descontados.map((item) => (
        <Texto key={item.item_despensa_id}>
          {item.nome}: −{item.quantidade_descontada} {item.unidade} (restam{" "}
          {item.quantidade_restante} {item.unidade})
        </Texto>
      ))}
      {resultado.ignorados.map((item, indice) => (
        <Texto key={`${item.nome}-${indice}`} variante="support" tom="textSecondary">
          {item.nome}: não descontado — {motivoDoIgnorado(item.motivo)}.
        </Texto>
      ))}
    </View>
  );
}
