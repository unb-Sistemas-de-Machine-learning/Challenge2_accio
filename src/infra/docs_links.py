import posixpath
import re

REPOSITORIO = "https://github.com/unb-Sistemas-de-Machine-learning/Challenge2_accio"
LINK_RELATIVO = re.compile(r"\]\(((?:\.\./)+[^)\s]*)\)")


def on_page_markdown(markdown, page, **kwargs):
    pasta = posixpath.dirname(f"docs/{page.file.src_uri}")

    def apontar_para_o_repositorio(link):
        alvo, separador, ancora = link.group(1).partition("#")
        caminho = posixpath.normpath(posixpath.join(pasta, alvo))
        if caminho.startswith("docs/"):
            return link.group(0)
        return f"]({REPOSITORIO}/blob/develop/{caminho}{separador}{ancora})"

    return LINK_RELATIVO.sub(apontar_para_o_repositorio, markdown)
