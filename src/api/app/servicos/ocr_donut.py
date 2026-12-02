import threading
from pathlib import Path

from artefatos.hub import ARQUIVOS_DO_ADAPTADOR, baixar_pesos
from inferencia.leitor import ImagemInvalida, LeitorDeNotas

from app.servicos.ocr import ImagemIlegivel, ResultadoDoOcr

ARQUIVO_DA_REVISAO = ".revisao"


def _pesos_ja_baixados(pasta: Path, revisao: str) -> bool:
    marcador = pasta / ARQUIVO_DA_REVISAO
    return (
        marcador.is_file()
        and marcador.read_text(encoding="utf-8") == revisao
        and all((pasta / nome).is_file() for nome in ARQUIVOS_DO_ADAPTADOR)
    )


class ServicoDonut:
    def __init__(self, leitor: LeitorDeNotas):
        self.leitor = leitor
        self.trava = threading.Lock()

    @classmethod
    def carregar(cls, revisao: str, pasta: Path) -> "ServicoDonut":
        if not _pesos_ja_baixados(pasta, revisao):
            baixar_pesos(revisao, pasta)
            (pasta / ARQUIVO_DA_REVISAO).write_text(revisao, encoding="utf-8")
        return cls(LeitorDeNotas.carregar(pasta))

    def ler(self, conteudo: bytes) -> ResultadoDoOcr:
        with self.trava:
            try:
                leitura = self.leitor.ler(conteudo)
            except ImagemInvalida as erro:
                raise ImagemIlegivel(str(erro)) from erro
        return ResultadoDoOcr(
            nota=leitura.nota.model_dump(mode="json") if leitura.nota else None,
            motivo_da_invalidez=leitura.motivo_da_invalidez,
            segundos=leitura.segundos,
        )
