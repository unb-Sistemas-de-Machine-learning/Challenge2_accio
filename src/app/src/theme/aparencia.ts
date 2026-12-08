import * as SecureStore from "expo-secure-store";
import { useSyncExternalStore } from "react";
import { Appearance } from "react-native";

export const APARENCIAS = [
  { valor: "light", titulo: "Claro" },
  { valor: "dark", titulo: "Escuro" },
  { valor: "system", titulo: "Do sistema" },
] as const;

export type Aparencia = (typeof APARENCIAS)[number]["valor"];

const CHAVE = "vima.aparencia";
const ouvintes = new Set<() => void>();
let atual: Aparencia = "light";

function aplicar(aparencia: Aparencia) {
  atual = aparencia;
  Appearance.setColorScheme(aparencia === "system" ? "unspecified" : aparencia);
  ouvintes.forEach((avisar) => avisar());
}

function assinar(ouvinte: () => void) {
  ouvintes.add(ouvinte);
  return () => {
    ouvintes.delete(ouvinte);
  };
}

export async function restaurarAparencia() {
  const salva = await SecureStore.getItemAsync(CHAVE).catch(() => null);
  aplicar(APARENCIAS.find((opcao) => opcao.valor === salva)?.valor ?? "light");
}

export function definirAparencia(aparencia: Aparencia) {
  aplicar(aparencia);
  void SecureStore.setItemAsync(CHAVE, aparencia);
}

export function useAparencia(): Aparencia {
  return useSyncExternalStore(assinar, () => atual);
}
