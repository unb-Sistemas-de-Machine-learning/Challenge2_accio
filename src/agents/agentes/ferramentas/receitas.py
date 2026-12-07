import re
from decimal import Decimal

from langchain_core.tools import BaseTool, tool
from receitas.busca import buscar
from receitas.embeddings import Codificador
from receitas.filtros import Filtros
from receitas.rerank import Reordenador

from agentes.banco import AbrirConexao

RESULTADOS_POR_BUSCA = 5
AVISO_DE_FILTRO = (
    "Nenhuma receita com os filtros {filtros}. Vários campos (categoria, culinária, "
    "tempo e nutrição por porção) ainda estão incompletos no acervo: repita a busca "
    "uma única vez sem esses filtros e diga ao usuário qual não pôde ser aplicado."
)
BASICOS_ASSUMIDOS = ("water", "salt")
CAMPOS_DA_BUSCA = (
    "id",
    "titulo",
    "culinaria",
    "categoria",
    "tempo_min",
    "kcal",
    "gordura_g",
    "acucar_g",
    "carboidrato_g",
    "proteina_g",
    "nutricao_estimada",
    "link",
)

INGREDIENTES_DA_RECEITA = """
    SELECT item, ARRAY(
        SELECT termo FROM unnest(%(termos)s::text[]) AS termo
        WHERE to_tsvector('english', item) @@ phraseto_tsquery('english', termo)
           OR to_tsvector('english', termo) @@ phraseto_tsquery('english', item)
    ) AS parecidos
    FROM receitas,
         unnest(string_to_array(ner_texto, ', ')) WITH ORDINALITY AS i(item, ordem)
    WHERE id = %(receita_id)s
    ORDER BY ordem
"""
RECEITA_COMPLETA = (
    "SELECT titulo, ingredientes_texto, instrucoes, link FROM receitas WHERE id = %s"
)


# Palavras que fazem do ingrediente outro produto: "tomato paste" não é "tomato".
MARCAS_DE_OUTRO_PRODUTO = (
    "almond", "soy", "coconut", "oat", "non dairy", "condensed", "evaporated",
    "paste", "puree", "tomato pure", "sauce", "soup", "broth", "stock", "bouillon",
    "powder", "noodle", "rice noodle", "dough", "mix", "sides", "vinegar", "starch",
    "chip", "sun dried", "green onion", "spring onion", "fried onion", "green bean", "sweet potato",
)  # fmt: skip


def _marcas(texto: str) -> set[str]:
    return {
        marca
        for marca in MARCAS_DE_OUTRO_PRODUTO
        if re.search(rf"\b{marca}(es|s)?\b", texto.lower())
    }


def mesmo_produto(ingrediente: str, item_da_despensa: str) -> bool:
    return _marcas(ingrediente) == _marcas(item_da_despensa)


def _numero(valor):
    return float(valor) if isinstance(valor, Decimal) else valor


def _resumo_da_receita(receita: dict) -> dict:
    resumo = {
        campo: _numero(receita[campo])
        for campo in CAMPOS_DA_BUSCA
        if receita.get(campo) is not None
    }
    resumo["ingredientes"] = receita["ner_texto"]
    return resumo


def criar_ferramentas_de_receitas(
    abrir_conexao: AbrirConexao,
    codificar: Codificador,
    reordenar: Reordenador | None = None,
) -> list[BaseTool]:
    @tool
    def buscar_receitas(
        consulta: str,
        culinaria: str | None = None,
        categoria: str | None = None,
        tempo_max: int | None = None,
        kcal_max: float | None = None,
        gordura_max: float | None = None,
        acucar_max: float | None = None,
        ingredientes: list[str] | None = None,
        com_algum_de: list[str] | None = None,
    ) -> list[dict]:
        """Busca receitas no acervo (que está em INGLÊS) e devolve as 5 melhores.
        `consulta` deve estar em inglês, com os termos que descrevem o prato e os
        ingredientes principais (ex.: "creamy chicken rice"). Os filtros são
        opcionais; use só os que o usuário pediu: `tempo_max` em minutos,
        `kcal_max`, `gordura_max` e `acucar_max` por porção, `culinaria` e
        `categoria` em inglês. `ingredientes` exige TODOS os itens (em inglês);
        `com_algum_de` exige pelo menos UM (em inglês). Cada receita traz `id`,
        `titulo` e `ingredientes` para você citar e passar ao cruzamento."""
        try:
            filtros = Filtros(
                culinaria=culinaria,
                categoria=categoria,
                tempo_max=tempo_max,
                kcal_max=kcal_max,
                gordura_max=gordura_max,
                acucar_max=acucar_max,
                ingredientes=tuple(ingredientes or ()),
                despensa=tuple(com_algum_de or ()),
            )
            with abrir_conexao() as conexao:
                candidatas = buscar(
                    conexao,
                    consulta,
                    codificar,
                    filtros,
                    RESULTADOS_POR_BUSCA,
                    reordenar=reordenar,
                )
        except ValueError as erro:
            return [{"erro": str(erro)}]
        usados = {
            nome: valor
            for nome, valor in {
                "culinaria": culinaria,
                "categoria": categoria,
                "tempo_max": tempo_max,
                "kcal_max": kcal_max,
                "gordura_max": gordura_max,
                "acucar_max": acucar_max,
            }.items()
            if valor is not None
        }
        if not candidatas and usados:
            return [{"aviso": AVISO_DE_FILTRO.format(filtros=usados)}]
        return [_resumo_da_receita(c.receita) for c in candidatas]

    @tool
    def ver_receita(receita_id: int) -> dict:
        """Devolve os ingredientes com quantidades e o modo de preparo (em
        inglês) de uma receita já encontrada por buscar_receitas. Use quando o
        usuário pedir como fazer. Traduza e resuma para o português."""
        with abrir_conexao() as conexao:
            linha = conexao.execute(RECEITA_COMPLETA, (receita_id,)).fetchone()
        if linha is None:
            return {"erro": f"receita {receita_id} não encontrada"}
        titulo, ingredientes_texto, instrucoes, link = linha
        return {
            "id": receita_id,
            "titulo": titulo,
            "ingredientes_com_quantidade": ingredientes_texto,
            "modo_de_preparo": instrucoes,
            "link": link,
        }

    @tool
    def cruzar_com_despensa(receita_id: int, itens_da_despensa: list[str]) -> dict:
        """Compara os ingredientes de UMA receita com o que o usuário tem e diz
        o que falta. `itens_da_despensa` são os nomes dos itens da despensa
        (veja consultar_despensa) TRADUZIDOS PARA INGLÊS, no singular ou plural
        (ex.: "arroz" vira "rice", "ovos" vira "eggs"). Devolve `tem`, `falta`
        e `assumidos` (água e sal, que se presume haver) com os ingredientes
        em inglês, e a `cobertura` (fração dos ingredientes que o usuário já
        tem; nula se a receita não lista ingredientes que se possa comparar). Use sempre antes de afirmar que o usuário consegue fazer uma
        receita ou de listar o que ele precisa comprar."""
        termos = [termo.strip() for termo in itens_da_despensa if termo.strip()]
        with abrir_conexao() as conexao:
            titulo = conexao.execute(
                "SELECT titulo FROM receitas WHERE id = %s", (receita_id,)
            ).fetchone()
            if titulo is None:
                return {"erro": f"receita {receita_id} não encontrada"}
            linhas = conexao.execute(
                INGREDIENTES_DA_RECEITA,
                {"termos": termos, "receita_id": receita_id},
            ).fetchall()
        tem, falta, assumidos = [], [], []
        for ingrediente, parecidos in linhas:
            if any(mesmo_produto(ingrediente, termo) for termo in parecidos):
                tem.append(ingrediente)
            elif ingrediente.lower() in BASICOS_ASSUMIDOS:
                assumidos.append(ingrediente)
            else:
                falta.append(ingrediente)
        principais = len(tem) + len(falta)
        return {
            "receita_id": receita_id,
            "titulo": titulo[0],
            "tem": tem,
            "falta": falta,
            "assumidos": assumidos,
            "cobertura": round(len(tem) / principais, 2) if principais else None,
        }

    return [buscar_receitas, ver_receita, cruzar_com_despensa]
