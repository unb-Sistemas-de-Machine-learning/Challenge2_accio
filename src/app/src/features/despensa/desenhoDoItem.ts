import type { NomeDoDesenho } from "../../ilustracoes/Ilustracao";
import type { Tinta } from "../../ilustracoes/Moldura";

const DESENHOS_POR_NOME: [RegExp, NomeDoDesenho, Tinta][] = [
  [/\btomates?\b/, "tomate", "tomate"],
  [/\balhos?\b/, "alho", "neutro"],
  [/\bcebolas?\b/, "cebola", "mostarda"],
  [/\bovos?\b/, "ovo", "tomate"],
  [/\b(limao|limoes)\b/, "limao", "mostarda"],
  [/\b(macarrao|penne|espaguete)\b/, "penne", "mostarda"],
  [/\b(pao|paes)\b/, "pao", "neutro"],
  [/\bcenouras?\b/, "cenoura", "oliva"],
];

export function desenhoDoItem(nome: string): { desenho: NomeDoDesenho; tinta: Tinta } | null {
  const simples = nome.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const achado = DESENHOS_POR_NOME.find(([padrao]) => padrao.test(simples));
  return achado ? { desenho: achado[1], tinta: achado[2] } : null;
}
