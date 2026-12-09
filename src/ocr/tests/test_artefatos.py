import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from artefatos.__main__ import main
from artefatos.hub import (
    ARQUIVOS_DO_ADAPTADOR,
    CHECKPOINT_BASE,
    ErroDeArtefato,
    _baixar_com_novas_tentativas,
    baixar_dataset,
    baixar_pesos,
    cartao_do_dataset,
    publicar_dataset,
    publicar_pesos,
    resolver_usuario,
)
from gerador.dataset import ARQUIVO_DO_DATASET, gerar_dataset

USUARIO = "angelo"


class ApiFalsa:
    def __init__(self, privado: bool = True, tags: tuple[str, ...] = ()):
        self.privado = privado
        self.tags = list(tags)
        self.chamadas: list[tuple] = []

    def whoami(self):
        return {"name": USUARIO}

    def create_repo(self, repo_id, **argumentos):
        self.chamadas.append(("create_repo", repo_id, argumentos))

    def repo_info(self, repo_id, repo_type):
        return SimpleNamespace(private=self.privado)

    def list_repo_refs(self, repo_id, repo_type):
        return SimpleNamespace(tags=[SimpleNamespace(name=t) for t in self.tags])

    def upload_folder(self, **argumentos):
        self.chamadas.append(("upload_folder", argumentos))

    def upload_file(self, **argumentos):
        self.chamadas.append(("upload_file", argumentos))

    def create_tag(self, repo_id, **argumentos):
        self.chamadas.append(("create_tag", repo_id, argumentos))

    def nomes(self) -> list[str]:
        return [chamada[0] for chamada in self.chamadas]


@pytest.fixture(scope="module")
def dataset_pequeno(tmp_path_factory) -> Path:
    pasta = tmp_path_factory.mktemp("dataset") / "ds"
    gerar_dataset(pasta, "t1", {"train": 3, "validation": 2, "test": 2})
    return pasta


@pytest.fixture
def copia_do_dataset(dataset_pequeno, tmp_path) -> Path:
    copia = tmp_path / "copia"
    shutil.copytree(dataset_pequeno, copia)
    return copia


@pytest.fixture
def adaptador(tmp_path) -> Path:
    pasta = tmp_path / "pesos"
    pasta.mkdir()
    for nome in ARQUIVOS_DO_ADAPTADOR:
        (pasta / nome).write_bytes(b"pesos de teste")
    return pasta


def _baixador_que_copia(origem: Path):
    def baixar(repo_id, repo_type, revision, local_dir):
        shutil.copytree(origem, local_dir, dirs_exist_ok=True)
        return local_dir

    return baixar


def test_publica_o_dataset_em_repositorio_privado_e_marca_a_versao(dataset_pequeno):
    api = ApiFalsa()

    repositorio = publicar_dataset(dataset_pequeno, "t1", USUARIO, api)

    assert repositorio == f"{USUARIO}/despensa-notas-sinteticas"
    criacao = api.chamadas[0]
    assert criacao[0] == "create_repo"
    assert criacao[2]["private"] is True
    assert api.nomes() == ["create_repo", "upload_folder", "upload_file", "create_tag"]
    assert api.chamadas[-1][2]["tag"] == "t1"
    envio = api.chamadas[1][1]
    assert envio["repo_type"] == "dataset"
    assert Path(envio["folder_path"]) == dataset_pequeno


def test_cartao_do_dataset_traz_versao_commit_hash_e_divisoes(dataset_pequeno):
    descricao = json.loads((dataset_pequeno / ARQUIVO_DO_DATASET).read_text())

    cartao = cartao_do_dataset(descricao, "angelo/repo")

    assert "(t1)" in cartao
    assert descricao["sha256_do_manifesto"] in cartao
    assert "| train | 3 |" in cartao
    assert "baixar-dataset --versao t1" in cartao


def test_recusa_publicar_com_versao_diferente_da_do_dataset(dataset_pequeno):
    api = ApiFalsa()

    with pytest.raises(ErroDeArtefato, match="versão pedida"):
        publicar_dataset(dataset_pequeno, "v9", USUARIO, api)

    assert api.chamadas == []


def test_recusa_publicar_dataset_com_imagem_alterada(copia_do_dataset):
    imagem = next((copia_do_dataset / "train" / "imagens").glob("*.jpg"))
    imagem.write_bytes(imagem.read_bytes() + b"x")
    api = ApiFalsa()

    with pytest.raises(ErroDeArtefato, match="hash diferente"):
        publicar_dataset(copia_do_dataset, "t1", USUARIO, api)

    assert api.chamadas == []


def test_recusa_publicar_dataset_com_manifesto_adulterado(copia_do_dataset):
    manifesto = copia_do_dataset / "manifesto.jsonl"
    manifesto.write_text(manifesto.read_text() + "\n")

    with pytest.raises(ErroDeArtefato, match="manifesto"):
        publicar_dataset(copia_do_dataset, "t1", USUARIO, ApiFalsa())


def test_recusa_pasta_que_nao_e_um_dataset(tmp_path):
    with pytest.raises(ErroDeArtefato, match="não é um dataset"):
        publicar_dataset(tmp_path, "v1", USUARIO, ApiFalsa())


def test_recusa_repositorio_publico_mesmo_que_ele_ja_exista(dataset_pequeno):
    api = ApiFalsa(privado=False)

    with pytest.raises(ErroDeArtefato, match="público"):
        publicar_dataset(dataset_pequeno, "t1", USUARIO, api)

    assert "upload_folder" not in api.nomes()


def test_recusa_republicar_uma_versao_existente(dataset_pequeno):
    api = ApiFalsa(tags=("t1",))

    with pytest.raises(ErroDeArtefato, match="já existe"):
        publicar_dataset(dataset_pequeno, "t1", USUARIO, api)

    assert "upload_folder" not in api.nomes()


def test_baixa_o_dataset_e_verifica(dataset_pequeno, tmp_path):
    destino = tmp_path / "baixado"

    resultado = baixar_dataset(
        "t1", destino, USUARIO, ApiFalsa(), _baixador_que_copia(dataset_pequeno)
    )

    assert resultado == destino
    assert (destino / ARQUIVO_DO_DATASET).is_file()


def test_download_com_arquivo_corrompido_e_recusado(copia_do_dataset, tmp_path):
    imagem = next((copia_do_dataset / "validation" / "imagens").glob("*.jpg"))
    imagem.write_bytes(b"corrompida")

    with pytest.raises(ErroDeArtefato, match="hash diferente"):
        baixar_dataset(
            "t1",
            tmp_path / "baixado",
            USUARIO,
            ApiFalsa(),
            _baixador_que_copia(copia_do_dataset),
        )


def test_download_da_versao_errada_e_recusado(dataset_pequeno, tmp_path):
    with pytest.raises(ErroDeArtefato, match="versão pedida"):
        baixar_dataset(
            "v2",
            tmp_path / "baixado",
            USUARIO,
            ApiFalsa(),
            _baixador_que_copia(dataset_pequeno),
        )


def test_baixa_o_dataset_pedindo_a_revisao_da_versao(dataset_pequeno, tmp_path):
    pedidos = []

    def baixar(repo_id, repo_type, revision, local_dir):
        pedidos.append((repo_id, repo_type, revision))
        shutil.copytree(dataset_pequeno, local_dir, dirs_exist_ok=True)

    baixar_dataset("t1", tmp_path / "b", USUARIO, ApiFalsa(), baixar)

    assert pedidos == [(f"{USUARIO}/despensa-notas-sinteticas", "dataset", "t1")]


def test_publica_os_pesos_com_cartao_e_tag(adaptador):
    api = ApiFalsa()

    repositorio = publicar_pesos(adaptador, "r3", "R3 da S1-11", USUARIO, api)

    assert repositorio == f"{USUARIO}/despensa-ocr-donut"
    assert api.nomes() == ["create_repo", "upload_folder", "upload_file", "create_tag"]
    cartao = api.chamadas[2][1]["path_or_fileobj"].decode()
    assert "R3 da S1-11" in cartao
    assert CHECKPOINT_BASE in cartao
    assert "baixar-pesos --versao r3" in cartao
    assert api.chamadas[1][1]["repo_type"] == "model"


def test_recusa_publicar_pesos_sem_os_arquivos_do_adaptador(tmp_path):
    (tmp_path / "adapter_config.json").write_text("{}")

    with pytest.raises(ErroDeArtefato, match="adapter_model.safetensors"):
        publicar_pesos(tmp_path, "r3", "x", USUARIO, ApiFalsa())


def test_recusa_republicar_versao_de_pesos(adaptador):
    with pytest.raises(ErroDeArtefato, match="já existe"):
        publicar_pesos(adaptador, "r3", "x", USUARIO, ApiFalsa(tags=("r3",)))


def test_baixa_os_pesos_e_confere_os_arquivos(adaptador, tmp_path):
    destino = tmp_path / "baixado"

    baixar_pesos("r3", destino, USUARIO, ApiFalsa(), _baixador_que_copia(adaptador))

    assert all((destino / nome).is_file() for nome in ARQUIVOS_DO_ADAPTADOR)


def test_download_de_pesos_incompletos_e_recusado(tmp_path):
    vazia = tmp_path / "vazia"
    vazia.mkdir()

    with pytest.raises(ErroDeArtefato, match="faltam"):
        baixar_pesos(
            "r3", tmp_path / "d", USUARIO, ApiFalsa(), _baixador_que_copia(vazia)
        )


def test_usuario_vem_do_argumento_depois_do_ambiente_e_por_ultimo_do_login(monkeypatch):
    monkeypatch.delenv("HF_USUARIO", raising=False)
    assert resolver_usuario("explicito", ApiFalsa()) == "explicito"
    assert resolver_usuario(None, ApiFalsa()) == USUARIO
    monkeypatch.setenv("HF_USUARIO", "do_ambiente")
    assert resolver_usuario(None, ApiFalsa()) == "do_ambiente"


def test_sem_usuario_e_sem_login_o_erro_orienta(monkeypatch):
    monkeypatch.delenv("HF_USUARIO", raising=False)

    class SemLogin:
        def whoami(self):
            raise RuntimeError("sem token")

    with pytest.raises(ErroDeArtefato, match="hf auth login"):
        resolver_usuario(None, SemLogin())


def test_linha_de_comando_publica_e_baixa(dataset_pequeno, tmp_path, capsys):
    api = ApiFalsa()

    main(
        [
            "--usuario",
            USUARIO,
            "publicar-dataset",
            "--pasta",
            str(dataset_pequeno),
            "--versao",
            "t1",
        ],
        api=api,
    )
    main(
        [
            "--usuario",
            USUARIO,
            "baixar-dataset",
            "--versao",
            "t1",
            "--destino",
            str(tmp_path / "b"),
        ],
        api=api,
        baixar=_baixador_que_copia(dataset_pequeno),
    )

    saida = capsys.readouterr().out
    assert "publicado em angelo/despensa-notas-sinteticas" in saida
    assert "baixado e verificado" in saida


def test_linha_de_comando_mostra_erro_curto_em_vez_de_traceback(dataset_pequeno):
    with pytest.raises(SystemExit) as saida:
        main(
            [
                "--usuario",
                USUARIO,
                "publicar-dataset",
                "--pasta",
                str(dataset_pequeno),
                "--versao",
                "v9",
            ],
            api=ApiFalsa(),
        )

    assert "ERRO: a pasta é do dataset t1" in str(saida.value)


def _erro_http(status: int) -> Exception:
    erro = RuntimeError(f"HTTP {status}")
    erro.response = SimpleNamespace(status_code=status)
    return erro


def test_download_espera_e_retoma_quando_o_hub_limita_as_requisicoes():
    chamadas, esperas = [], []

    def baixar(**pedido):
        chamadas.append(pedido)
        if len(chamadas) < 3:
            raise _erro_http(429)

    _baixar_com_novas_tentativas(baixar, esperas.append, repo_id="x")

    assert len(chamadas) == 3
    assert len(esperas) == 2


def test_download_nao_repete_erro_que_nao_e_de_limite():
    def baixar(**pedido):
        raise _erro_http(404)

    with pytest.raises(RuntimeError, match="404"):
        _baixar_com_novas_tentativas(baixar, lambda segundos: None, repo_id="x")


def test_download_desiste_depois_das_tentativas():
    chamadas = []

    def baixar(**pedido):
        chamadas.append(1)
        raise _erro_http(429)

    with pytest.raises(RuntimeError, match="429"):
        _baixar_com_novas_tentativas(baixar, lambda segundos: None, repo_id="x")

    assert len(chamadas) == 4
