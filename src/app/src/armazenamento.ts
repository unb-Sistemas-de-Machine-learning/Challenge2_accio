import * as SecureStore from "expo-secure-store";

export const lerValor = (chave: string) => SecureStore.getItemAsync(chave);
export const gravarValor = (chave: string, valor: string) =>
  SecureStore.setItemAsync(chave, valor);
export const apagarValor = (chave: string) => SecureStore.deleteItemAsync(chave);
