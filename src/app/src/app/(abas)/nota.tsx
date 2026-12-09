import { router } from "expo-router";
import { Platform, View } from "react-native";
import Aviso from "../../components/Aviso";
import Botao from "../../components/Botao";
import Tela from "../../components/Tela";
import Texto from "../../components/Texto";
import LendoNota from "../../features/notas/components/LendoNota";
import NotaRevisaoModal from "../../features/notas/components/NotaRevisaoModal";
import PapelDaNota, { Tracejado } from "../../features/notas/components/PapelDaNota";
import { useEnvioNota } from "../../features/notas/hooks/useEnvioNota";
import Ilustracao from "../../ilustracoes/Ilustracao";

export default function NotaPage() {
  const notas = useEnvioNota();

  return (
    <>
      <Tela
        titulo="Enviar nota"
        apoio="A nota vira itens da despensa. Você confere tudo antes de salvar."
        desenho="penne"
        tinta="mostarda"
      >
        {notas.enviando ? (
          <LendoNota />
        ) : (
          <PapelDaNota>
            <View style={{ alignItems: "center" }}>
              <Ilustracao nome="notaComIngredientes" largura={208} />
            </View>
            <Texto variante="label" tom="textSecondary">
              Para uma boa leitura
            </Texto>
            <Tracejado />
            <Texto variante="receipt">1. Nota inteira dentro da foto</Texto>
            <Texto variante="receipt">2. Boa luz, sem sombra</Texto>
            <Texto variante="receipt">3. Papel esticado, sem dobras</Texto>
          </PapelDaNota>
        )}
        <Aviso tom="info" texto="Cubra o CPF e outros dados pessoais antes de fotografar." />
        {notas.aviso ? <Aviso {...notas.aviso} /> : null}
        {notas.aviso?.tom === "success" ? (
          <Botao titulo="Ver despensa" variante="terciario" onPress={() => router.navigate("/despensa")} />
        ) : null}
        <Botao
          titulo="Tirar foto da nota"
          icone="camera"
          desabilitado={notas.enviando}
          onPress={() => void notas.escolherFoto("camera")}
        />
        <Botao
          titulo="Escolher da galeria"
          icone="image"
          variante="secundario"
          desabilitado={notas.enviando}
          onPress={() => void notas.escolherFoto("galeria")}
        />
        {Platform.OS === "web" ? (
          <Botao
            titulo="Testar com uma nota de exemplo"
            icone="file-text"
            variante="terciario"
            desabilitado={notas.enviando}
            onPress={() => void notas.enviarExemplo()}
          />
        ) : null}
      </Tela>
      {notas.rascunho ? (
        <NotaRevisaoModal
          key={notas.rascunho.nota_id}
          rascunho={notas.rascunho}
          confirmando={notas.confirmando}
          cancelando={notas.cancelando}
          erro={notas.erro}
          onConcluir={notas.concluirNota}
          onCancelar={() => void notas.cancelarNota()}
        />
      ) : null}
    </>
  );
}
