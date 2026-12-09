import { useCallback, useRef, useState } from "react";
import { requisitarApi, mensagemDeFalha } from "../../../api/cliente";
import { useAutenticacao } from "../../../auth/ContextoAutenticacao";
import { DadosProduto, isProduto, Produto } from "../types";

function mensagemDoErro(erro: unknown, fallback: string): string {
  return mensagemDeFalha(erro, fallback);
}

export function useDespensa() {
  const { token, invalidarSessao } = useAutenticacao();
  const listaCarregada = useRef(false);
  const [produtos, setProdutos] = useState<Produto[]>([]);
  const [carregando, setCarregando] = useState(false);
  const [salvando, setSalvando] = useState(false);
  const [excluindoId, setExcluindoId] = useState<number | null>(null);
  const [erro, setErro] = useState("");
  const [resultado, setResultado] = useState("");

  const requisitar = useCallback(
    async (path: string, init?: RequestInit): Promise<Response> => {
      if (!token) throw new Error("Entre novamente para acessar sua despensa.");
      return requisitarApi(path, token, init, invalidarSessao);
    },
    [token, invalidarSessao],
  );

  const carregar = useCallback(async () => {
    setCarregando(true);
    setErro("");
    listaCarregada.current = false;
    try {
      const resposta = await requisitar("/despensa");
      const dados: unknown = await resposta.json();
      if (!Array.isArray(dados) || !dados.every(isProduto)) {
        throw new Error("A API retornou uma lista de produtos inválida.");
      }
      setProdutos(dados);
      listaCarregada.current = true;
    } catch (falha) {
      setErro(mensagemDoErro(falha, "Não foi possível carregar a despensa."));
    } finally {
      setCarregando(false);
    }
  }, [requisitar]);

  async function adicionar(dados: DadosProduto): Promise<boolean> {
    setSalvando(true);
    setErro("");
    try {
      const resposta = await requisitar("/despensa/itens", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(dados),
      });
      const criado: unknown = await resposta.json();
      if (!isProduto(criado)) {
        throw new Error("A API retornou um produto criado inválido.");
      }
      if (listaCarregada.current) {
        setProdutos((atuais) => [
          ...atuais.filter((produto) => produto.id !== criado.id),
          criado,
        ]);
      } else {
        try {
          const lista = await requisitar("/despensa");
          const dados: unknown = await lista.json();
          if (!Array.isArray(dados) || !dados.every(isProduto)) {
            throw new Error("A API retornou uma lista de produtos inválida.");
          }
          setProdutos([
            ...dados.filter((produto) => produto.id !== criado.id),
            criado,
          ]);
          listaCarregada.current = true;
        } catch (falha) {
          setProdutos((atuais) => [
            ...atuais.filter((produto) => produto.id !== criado.id),
            criado,
          ]);
          setErro(
            `Produto adicionado, mas a lista não foi atualizada: ${mensagemDoErro(
              falha,
              "erro desconhecido",
            )}`,
          );
        }
      }
      setResultado(`${criado.nome} está na sua despensa.`);
      return true;
    } catch (falha) {
      setErro(mensagemDoErro(falha, "Não foi possível adicionar o produto."));
      return false;
    } finally {
      setSalvando(false);
    }
  }

  async function atualizar(id: number, dados: DadosProduto): Promise<boolean> {
    setSalvando(true);
    setErro("");
    try {
      const resposta = await requisitar(`/despensa/itens/${id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(dados),
      });
      const atualizado: unknown = await resposta.json();
      if (!isProduto(atualizado)) {
        throw new Error("A API retornou um produto atualizado inválido.");
      }
      setProdutos((atuais) =>
        atuais.map((produto) => (produto.id === atualizado.id ? atualizado : produto)),
      );
      setResultado(`${atualizado.nome} foi atualizado.`);
      return true;
    } catch (falha) {
      setErro(mensagemDoErro(falha, "Não foi possível atualizar o produto."));
      return false;
    } finally {
      setSalvando(false);
    }
  }

  async function remover(produto: Produto): Promise<boolean> {
    setExcluindoId(produto.id);
    setErro("");
    try {
      await requisitar(`/despensa/itens/${produto.id}`, { method: "DELETE" });
      setProdutos((atuais) => atuais.filter((item) => item.id !== produto.id));
      setResultado(`${produto.nome} saiu da despensa.`);
      return true;
    } catch (falha) {
      setErro(mensagemDoErro(falha, "Não foi possível excluir o produto."));
      return false;
    } finally {
      setExcluindoId(null);
    }
  }

  function limparErro() {
    setErro("");
  }

  return {
    produtos,
    carregando,
    salvando,
    excluindoId,
    erro,
    resultado,
    carregar,
    adicionar,
    atualizar,
    remover,
    limparErro,
  };
}
