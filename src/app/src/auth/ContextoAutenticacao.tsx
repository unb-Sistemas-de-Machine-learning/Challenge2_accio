import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import * as SecureStore from "expo-secure-store";
import {
  ErroDaApi,
  lerSessao,
  lerUsuario,
  requisitarApi,
  UsuarioAutenticado,
} from "../api/cliente";

const CHAVE_TOKEN = "gestor-despensa.access-token";

type EstadoAutenticacao =
  | "carregando"
  | "autenticado"
  | "nao-autenticado"
  | "erro";

type Credenciais = { email: string; senha: string };

type ContextoAutenticacao = {
  estado: EstadoAutenticacao;
  usuario: UsuarioAutenticado | null;
  token: string | null;
  erro: string;
  entrar: (credenciais: Credenciais) => Promise<void>;
  cadastrar: (credenciais: Credenciais) => Promise<void>;
  sair: () => Promise<void>;
  invalidarSessao: () => Promise<void>;
  restaurarSessao: () => Promise<void>;
};

const Contexto = createContext<ContextoAutenticacao | null>(null);

export function ProvedorAutenticacao({
  children,
}: {
  children: React.ReactNode;
}) {
  const [estado, setEstado] = useState<EstadoAutenticacao>("carregando");
  const [usuario, setUsuario] = useState<UsuarioAutenticado | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [erro, setErro] = useState("");

  const invalidarSessao = useCallback(async () => {
    try {
      await SecureStore.deleteItemAsync(CHAVE_TOKEN);
      setToken(null);
      setUsuario(null);
      setErro("");
      setEstado("nao-autenticado");
    } catch (falha) {
      const mensagem =
        falha instanceof Error
          ? falha.message
          : "Não foi possível remover a sessão salva.";
      setErro(mensagem);
      setEstado("erro");
      throw falha;
    }
  }, []);

  const lerSessaoSalva = useCallback(async () => {
    const tokenSalvo = await SecureStore.getItemAsync(CHAVE_TOKEN);
    if (!tokenSalvo) return null;

    try {
      const resposta = await requisitarApi("/auth/me", tokenSalvo);
      const conta: unknown = await resposta.json();
      const usuarioAtual = lerUsuario(conta);
      if (!usuarioAtual) {
        throw new Error("A API retornou uma conta em formato inválido.");
      }
      return { token: tokenSalvo, usuario: usuarioAtual };
    } catch (falha) {
      if (falha instanceof ErroDaApi && falha.status === 401) {
        await SecureStore.deleteItemAsync(CHAVE_TOKEN);
        return null;
      }
      throw falha;
    }
  }, []);

  const restaurarSessao = useCallback(async () => {
    setEstado("carregando");
    setErro("");
    try {
      const sessao = await lerSessaoSalva();
      setToken(sessao?.token ?? null);
      setUsuario(sessao?.usuario ?? null);
      setEstado(sessao ? "autenticado" : "nao-autenticado");
    } catch (falha) {
      setErro(
        falha instanceof Error
          ? falha.message
          : "Não foi possível restaurar a sessão.",
      );
      setEstado("erro");
    }
  }, [lerSessaoSalva]);

  useEffect(() => {
    let ativo = true;
    lerSessaoSalva()
      .then((sessao) => {
        if (!ativo) return;
        setToken(sessao?.token ?? null);
        setUsuario(sessao?.usuario ?? null);
        setEstado(sessao ? "autenticado" : "nao-autenticado");
      })
      .catch((falha: unknown) => {
        if (!ativo) return;
        setErro(
          falha instanceof Error
            ? falha.message
            : "Não foi possível restaurar a sessão.",
        );
        setEstado("erro");
      });
    return () => {
      ativo = false;
    };
  }, [lerSessaoSalva]);

  const autenticar = useCallback(
    async (rota: "/auth/login" | "/auth/cadastro", credenciais: Credenciais) => {
      const resposta = await requisitarApi(rota, null, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(credenciais),
      });
      const sessao = lerSessao(await resposta.json());
      if (!sessao) {
        throw new Error("A API retornou uma sessão em formato inválido.");
      }
      await SecureStore.setItemAsync(CHAVE_TOKEN, sessao.access_token);
      setToken(sessao.access_token);
      setUsuario(sessao.usuario);
      setErro("");
      setEstado("autenticado");
    },
    [],
  );

  const entrar = useCallback(
    (credenciais: Credenciais) => autenticar("/auth/login", credenciais),
    [autenticar],
  );
  const cadastrar = useCallback(
    (credenciais: Credenciais) => autenticar("/auth/cadastro", credenciais),
    [autenticar],
  );
  const sair = useCallback(() => invalidarSessao(), [invalidarSessao]);

  const valor = useMemo(
    () => ({
      estado,
      usuario,
      token,
      erro,
      entrar,
      cadastrar,
      sair,
      invalidarSessao,
      restaurarSessao,
    }),
    [
      estado,
      usuario,
      token,
      erro,
      entrar,
      cadastrar,
      sair,
      invalidarSessao,
      restaurarSessao,
    ],
  );

  return <Contexto.Provider value={valor}>{children}</Contexto.Provider>;
}

export function useAutenticacao(): ContextoAutenticacao {
  const contexto = useContext(Contexto);
  if (!contexto) {
    throw new Error(
      "useAutenticacao precisa ser usado dentro de ProvedorAutenticacao.",
    );
  }
  return contexto;
}
