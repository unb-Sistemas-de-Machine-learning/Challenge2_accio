export const lerValor = async (chave: string) => localStorage.getItem(chave);
export const gravarValor = async (chave: string, valor: string) =>
  localStorage.setItem(chave, valor);
export const apagarValor = async (chave: string) => localStorage.removeItem(chave);
