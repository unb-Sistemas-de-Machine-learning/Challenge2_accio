import hashlib
import json
import os
import time
from collections.abc import Callable
from pathlib import Path

from gerador.dataset import ARQUIVO_DE_MANIFESTO, ARQUIVO_DO_DATASET, verificar_dataset

REPOSITORIO_DO_DATASET = "despensa-notas-sinteticas"
REPOSITORIO_DOS_PESOS = "despensa-ocr-donut"
ARQUIVOS_DO_ADAPTADOR = ("adapter_config.json", "adapter_model.safetensors")
CHECKPOINT_BASE = "naver-clova-ix/donut-base-finetuned-cord-v2"
VARIAVEL_DO_USUARIO = "HF_USUARIO"
TIPO_DATASET = "dataset"
TIPO_MODELO = "model"
LIMITE_DE_REQUISICOES_EXCEDIDO = 429
ESPERA_DO_LIMITE_EM_SEGUNDOS = 310
TENTATIVAS_DE_DOWNLOAD = 4


class ErroDeArtefato(Exception):
    pass


def _api_padrao():
    from huggingface_hub import HfApi

    return HfApi()


def _baixar_padrao(**argumentos) -> str:
    from huggingface_hub import snapshot_download

    return snapshot_download(**argumentos)


def _baixar_com_novas_tentativas(
    baixar: Callable[..., str], esperar: Callable[[float], None] = time.sleep, **pedido
) -> None:
    for tentativa in range(1, TENTATIVAS_DE_DOWNLOAD + 1):
        try:
            baixar(**pedido)
            return
        except Exception as erro:
            limitado = (
                getattr(getattr(erro, "response", None), "status_code", None)
                == LIMITE_DE_REQUISICOES_EXCEDIDO
            )
            if not limitado or tentativa == TENTATIVAS_DE_DOWNLOAD:
                raise
            print(
                f"Limite de requisições do Hub; esperando {ESPERA_DO_LIMITE_EM_SEGUNDOS} s "
                f"e retomando (tentativa {tentativa} de {TENTATIVAS_DE_DOWNLOAD})"
            )
            esperar(ESPERA_DO_LIMITE_EM_SEGUNDOS)


def resolver_usuario(usuario: str | None, api) -> str:
    resolvido = usuario or os.environ.get(VARIAVEL_DO_USUARIO)
    if resolvido:
        return resolvido
    try:
        return api.whoami()["name"]
    except Exception as erro:
        raise ErroDeArtefato(
            f"Informe o usuário do Hugging Face com --usuario ou {VARIAVEL_DO_USUARIO}, "
            f"ou entre com `hf auth login`. Causa: {str(erro).splitlines()[0][:200]}"
        ) from erro


def _ler_descricao_do_dataset(pasta: Path) -> dict:
    arquivo = pasta / ARQUIVO_DO_DATASET
    if not arquivo.is_file():
        raise ErroDeArtefato(f"{arquivo} não existe; esta pasta não é um dataset v1")
    return json.loads(arquivo.read_text(encoding="utf-8"))


def _exigir_dataset_integro(pasta: Path, versao: str) -> dict:
    descricao = _ler_descricao_do_dataset(pasta)
    if descricao["versao"] != versao:
        raise ErroDeArtefato(
            f"a pasta é do dataset {descricao['versao']}, mas a versão pedida é {versao}"
        )
    hash_do_manifesto = hashlib.sha256((pasta / ARQUIVO_DE_MANIFESTO).read_bytes())
    if hash_do_manifesto.hexdigest() != descricao["sha256_do_manifesto"]:
        raise ErroDeArtefato(
            "o manifesto não bate com o hash registrado em dataset.json"
        )
    problemas = verificar_dataset(pasta)
    if problemas:
        raise ErroDeArtefato("dataset com problemas: " + "; ".join(problemas[:3]))
    return descricao


def _exigir_repositorio_privado(api, repositorio: str, tipo: str) -> None:
    api.create_repo(repositorio, repo_type=tipo, private=True, exist_ok=True)
    if not api.repo_info(repositorio, repo_type=tipo).private:
        raise ErroDeArtefato(
            f"{repositorio} é público; torne-o privado antes de publicar"
        )


def _exigir_versao_nova(api, repositorio: str, tipo: str, versao: str) -> None:
    publicadas = {
        tag.name for tag in api.list_repo_refs(repositorio, repo_type=tipo).tags
    }
    if versao in publicadas:
        raise ErroDeArtefato(
            f"a versão {versao} já existe em {repositorio}; versões publicadas não mudam"
        )


def cartao_do_dataset(descricao: dict, repositorio: str) -> str:
    linhas_das_divisoes = [
        f"| {nome} | {dados['notas']} | {dados['primeira_semente']} a {dados['ultima_semente']} |"
        for nome, dados in descricao["divisoes"].items()
    ]
    return "\n".join(
        [
            f"# Notas fiscais sintéticas ({descricao['versao']})",
            "",
            "Dataset sintético do OCR do gestor de despensa. Fotos de cupons fiscais",
            "geradas por código, com o rótulo (JSON) de cada nota. Não contém notas reais.",
            "",
            f"- Versão: `{descricao['versao']}`",
            f"- Commit do gerador: `{descricao.get('gerador_commit')}`",
            f"- Hash do manifesto: `{descricao['sha256_do_manifesto']}`",
            "",
            "| Divisão | Notas | Sementes |",
            "|---|---|---|",
            *linhas_das_divisoes,
            "",
            "Formato `imagefolder` do Hugging Face: cada divisão tem `imagens/` e",
            "`metadata.jsonl` (`file_name` e `ground_truth` com `gt_parse`).",
            "",
            "Baixar e verificar:",
            "",
            "```bash",
            f"python -m artefatos baixar-dataset --versao {descricao['versao']} --destino data/ocr/{descricao['versao']}",
            "```",
            "",
            f"Repositório: `{repositorio}`.",
            "",
        ]
    )


def cartao_dos_pesos(versao: str, descricao: str, repositorio: str) -> str:
    return "\n".join(
        [
            f"# Adaptador LoRA do OCR do gestor de despensa ({versao})",
            "",
            descricao,
            "",
            f"- Versão: `{versao}`",
            f"- Modelo base: `{CHECKPOINT_BASE}`",
            "- Conteúdo: pesos do LoRA e das linhas novas do vocabulário (tags do formato).",
            "  Não é um modelo completo: precisa do modelo base e do vocabulário estendido.",
            "",
            "Baixar:",
            "",
            "```bash",
            f"python -m artefatos baixar-pesos --versao {versao} --destino weights/ocr/{versao}",
            "```",
            "",
            f"Repositório: `{repositorio}`.",
            "",
        ]
    )


def publicar_dataset(
    pasta: Path, versao: str, usuario: str | None = None, api=None
) -> str:
    api = api or _api_padrao()
    descricao = _exigir_dataset_integro(pasta, versao)
    repositorio = f"{resolver_usuario(usuario, api)}/{REPOSITORIO_DO_DATASET}"
    _exigir_repositorio_privado(api, repositorio, TIPO_DATASET)
    _exigir_versao_nova(api, repositorio, TIPO_DATASET, versao)
    api.upload_folder(
        folder_path=str(pasta),
        repo_id=repositorio,
        repo_type=TIPO_DATASET,
        commit_message=f"Dataset {versao}",
    )
    api.upload_file(
        path_or_fileobj=cartao_do_dataset(descricao, repositorio).encode("utf-8"),
        path_in_repo="README.md",
        repo_id=repositorio,
        repo_type=TIPO_DATASET,
        commit_message=f"Cartão do dataset {versao}",
    )
    api.create_tag(repositorio, tag=versao, repo_type=TIPO_DATASET)
    return repositorio


def baixar_dataset(
    versao: str,
    destino: Path,
    usuario: str | None = None,
    api=None,
    baixar: Callable[..., str] | None = None,
) -> Path:
    api = api or _api_padrao()
    repositorio = f"{resolver_usuario(usuario, api)}/{REPOSITORIO_DO_DATASET}"
    _baixar_com_novas_tentativas(
        baixar or _baixar_padrao,
        repo_id=repositorio,
        repo_type=TIPO_DATASET,
        revision=versao,
        local_dir=str(destino),
    )
    _exigir_dataset_integro(destino, versao)
    return destino


def _exigir_adaptador(pasta: Path) -> None:
    faltando = [nome for nome in ARQUIVOS_DO_ADAPTADOR if not (pasta / nome).is_file()]
    if faltando:
        raise ErroDeArtefato(f"faltam na pasta dos pesos: {', '.join(faltando)}")


def publicar_pesos(
    pasta: Path, versao: str, descricao: str, usuario: str | None = None, api=None
) -> str:
    api = api or _api_padrao()
    _exigir_adaptador(pasta)
    repositorio = f"{resolver_usuario(usuario, api)}/{REPOSITORIO_DOS_PESOS}"
    _exigir_repositorio_privado(api, repositorio, TIPO_MODELO)
    _exigir_versao_nova(api, repositorio, TIPO_MODELO, versao)
    api.upload_folder(
        folder_path=str(pasta),
        repo_id=repositorio,
        repo_type=TIPO_MODELO,
        commit_message=f"Pesos {versao}",
    )
    api.upload_file(
        path_or_fileobj=cartao_dos_pesos(versao, descricao, repositorio).encode(
            "utf-8"
        ),
        path_in_repo="README.md",
        repo_id=repositorio,
        repo_type=TIPO_MODELO,
        commit_message=f"Cartão dos pesos {versao}",
    )
    api.create_tag(repositorio, tag=versao, repo_type=TIPO_MODELO)
    return repositorio


def baixar_pesos(
    versao: str,
    destino: Path,
    usuario: str | None = None,
    api=None,
    baixar: Callable[..., str] | None = None,
) -> Path:
    api = api or _api_padrao()
    repositorio = f"{resolver_usuario(usuario, api)}/{REPOSITORIO_DOS_PESOS}"
    _baixar_com_novas_tentativas(
        baixar or _baixar_padrao,
        repo_id=repositorio,
        repo_type=TIPO_MODELO,
        revision=versao,
        local_dir=str(destino),
    )
    _exigir_adaptador(destino)
    return destino
