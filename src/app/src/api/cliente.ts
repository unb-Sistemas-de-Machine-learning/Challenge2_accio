const API = process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000";

export class ErroDaApi extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ErroDaApi";
  }
}

async function mensagemDeErro(resposta: Response): Promise<string> {
  const texto = await resposta.text();
  if (!texto) return `Erro HTTP ${resposta.status}`;

  try {
    const dados: unknown = JSON.parse(texto);
    if (typeof dados === "object" && dados !== null) {
      const erro = dados as Record<string, unknown>;
      if (typeof erro.detalhe === "string") return erro.detalhe;
      if (typeof erro.detail === "string") return erro.detail;
    }
  } catch {
    if (resposta.status >= 500) {
      return "O servidor teve um problema. Tente de novo em instantes.";
    }
    return texto;
  }
  return texto;
}

export async function requisitarApi(
  caminho: string,
  token: string | null,
  init: RequestInit = {},
  aoNaoAutorizado?: () => Promise<void>,
): Promise<Response> {
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);

  let resposta: Response;
  try {
    resposta = await fetch(`${API}${caminho}`, { ...init, headers });
  } catch {
    throw new Error("Não consegui falar com o servidor. Confira a conexão e tente de novo.");
  }
  if (!resposta.ok) {
    const erro = new ErroDaApi(
      await mensagemDeErro(resposta),
      resposta.status,
    );
    if (resposta.status === 401 && aoNaoAutorizado) {
      await aoNaoAutorizado();
    }
    throw erro;
  }
  return resposta;
}

export type UsuarioAutenticado = {
  id: string;
  email: string;
};

export type PerfilSalvo = {
  perfil: "pratico" | "nutricao";
  aversoes_alergias: string[];
  preferencias: string[];
};

export type SessaoAutenticada = {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
  usuario: UsuarioAutenticado;
};

function isUsuario(valor: unknown): valor is UsuarioAutenticado {
  if (typeof valor !== "object" || valor === null) return false;
  const usuario = valor as Record<string, unknown>;
  return typeof usuario.id === "string" && typeof usuario.email === "string";
}

export function lerSessao(valor: unknown): SessaoAutenticada | null {
  if (typeof valor !== "object" || valor === null) return null;
  const sessao = valor as Record<string, unknown>;
  if (
    typeof sessao.access_token !== "string" ||
    sessao.token_type !== "bearer" ||
    typeof sessao.expires_in !== "number" ||
    !isUsuario(sessao.usuario)
  ) {
    return null;
  }
  return {
    access_token: sessao.access_token,
    token_type: "bearer",
    expires_in: sessao.expires_in,
    usuario: sessao.usuario,
  };
}

export function lerUsuario(valor: unknown): UsuarioAutenticado | null {
  return isUsuario(valor) ? valor : null;
}

export function lerPerfilSalvo(valor: unknown): PerfilSalvo | null {
  if (typeof valor !== "object" || valor === null) return null;
  const perfil = valor as Record<string, unknown>;
  if (
    (perfil.perfil !== "pratico" && perfil.perfil !== "nutricao") ||
    !Array.isArray(perfil.aversoes_alergias) ||
    !perfil.aversoes_alergias.every((item) => typeof item === "string") ||
    !Array.isArray(perfil.preferencias) ||
    !perfil.preferencias.every((item) => typeof item === "string")
  ) {
    return null;
  }
  return {
    perfil: perfil.perfil,
    aversoes_alergias: perfil.aversoes_alergias,
    preferencias: perfil.preferencias,
  };
}
