import { router } from "expo-router";
import type { UtilizacaoDeReceita } from "./types";

export function abrirUltimasReceitas() {
  router.push("/(abas)/receitas/ultimas-receitas");
}

export function abrirPreparo(uso: UtilizacaoDeReceita, doHistorico = false) {
  router.push({
    pathname: "/(abas)/receitas/receita-preparo",
    params: {
      uso_id: String(uso.id),
      receita: JSON.stringify(uso.receita),
      mostrar_nutricao: String(uso.mostrar_nutricao),
      desconto: JSON.stringify(uso.desconto),
      do_historico: String(doHistorico),
    },
  });
}
