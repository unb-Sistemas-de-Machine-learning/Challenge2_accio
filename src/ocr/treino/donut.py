import random
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from PIL import Image
from torch.utils.data import DataLoader, Dataset
from transformers import (
    DonutProcessor,
    VisionEncoderDecoderConfig,
    VisionEncoderDecoderModel,
)

from treino.dados import Amostra
from treino.entrada import ENTRADA_PADRAO, Entrada, gravar_entrada
from treino.formato import TOKEN_DE_TAREFA, nota_para_tokens, tokens_especiais

CHECKPOINT_CORD_V2 = "naver-clova-ix/donut-base-finetuned-cord-v2"
ALVOS_DO_DECODER = ["q_proj", "k_proj", "v_proj", "out_proj"]
ALVOS_DO_ENCODER = ["query", "key", "value"]
IGNORAR_NA_PERDA = -100
LIMITE_DE_POSICOES_DO_DECODER = 768
FRACAO_DA_QUEDA_DA_TAXA = 0.9


@dataclass(frozen=True)
class ConfigLora:
    posto: int = 16
    alfa: int = 32
    dropout: float = 0.05


@dataclass
class Donut:
    modelo: torch.nn.Module
    processador: DonutProcessor
    dispositivo: torch.device
    entrada: Entrada = ENTRADA_PADRAO

    @property
    def tokenizador(self):
        return self.processador.tokenizer

    @property
    def id_da_tarefa(self) -> int:
        return self.tokenizador.convert_tokens_to_ids(TOKEN_DE_TAREFA)


def escolher_dispositivo() -> torch.device:
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def _desamarrar_saida_da_entrada(decoder: torch.nn.Module) -> None:
    entrada = decoder.get_input_embeddings()
    saida = decoder.get_output_embeddings()
    saida.weight = torch.nn.Parameter(entrada.weight.detach().clone())
    decoder.config.tie_word_embeddings = False


def preparar_base(
    checkpoint: str = CHECKPOINT_CORD_V2, entrada: Entrada = ENTRADA_PADRAO
) -> tuple:
    processador = DonutProcessor.from_pretrained(checkpoint)
    processador.image_processor.size = entrada.tamanho
    tokenizador = processador.tokenizer
    novos = [t for t in tokens_especiais() if t not in tokenizador.get_vocab()]
    tokenizador.add_tokens(novos, special_tokens=True)
    configuracao = VisionEncoderDecoderConfig.from_pretrained(checkpoint)
    configuracao.encoder.image_size = [entrada.altura, entrada.largura]
    modelo = VisionEncoderDecoderModel.from_pretrained(checkpoint, config=configuracao)
    modelo.decoder.resize_token_embeddings(len(tokenizador))
    _desamarrar_saida_da_entrada(modelo.decoder)
    return modelo, processador, tokenizador.convert_tokens_to_ids(novos)


def carregar(
    checkpoint: str = CHECKPOINT_CORD_V2,
    lora: ConfigLora = ConfigLora(),
    dispositivo: torch.device | None = None,
    entrada: Entrada = ENTRADA_PADRAO,
) -> Donut:
    dispositivo = dispositivo or escolher_dispositivo()
    modelo, processador, ids_novos = preparar_base(checkpoint, entrada)
    configuracao = LoraConfig(
        r=lora.posto,
        lora_alpha=lora.alfa,
        lora_dropout=lora.dropout,
        target_modules=[*ALVOS_DO_DECODER, *ALVOS_DO_ENCODER],
        trainable_token_indices={"embed_tokens": ids_novos, "lm_head": ids_novos},
    )
    modelo_lora = get_peft_model(modelo, configuracao).to(dispositivo)
    modelo.gradient_checkpointing_enable(
        gradient_checkpointing_kwargs={"use_reentrant": False}
    )
    return Donut(modelo_lora, processador, dispositivo, entrada)


def salvar_adaptador(donut: Donut, pasta: Path) -> None:
    donut.modelo.save_pretrained(pasta)
    gravar_entrada(pasta, donut.entrada)


def _ids_do_alvo(donut: Donut, amostra: Amostra, limite: int) -> list[int]:
    texto = nota_para_tokens(amostra.rotulo) + donut.tokenizador.eos_token
    return donut.tokenizador(
        texto, add_special_tokens=False, max_length=limite, truncation=True
    ).input_ids


def medir_tokens(donut: Donut, amostras: list[Amostra]) -> list[int]:
    return [len(_ids_do_alvo(donut, a, 10_000)) for a in amostras]


def preparar_imagem(donut: Donut, imagem: Image.Image) -> torch.Tensor:
    pixels = donut.processador.image_processor(
        imagem.convert("RGB"), return_tensors="pt"
    )
    return pixels.pixel_values[0]


class ConjuntoDeNotas(Dataset):
    def __init__(self, donut: Donut, amostras: list[Amostra]):
        self.donut = donut
        self.amostras = amostras

    def __len__(self) -> int:
        return len(self.amostras)

    def __getitem__(self, indice: int) -> dict:
        amostra = self.amostras[indice]
        return {
            "pixel_values": preparar_imagem(self.donut, Image.open(amostra.imagem)),
            "ids": _ids_do_alvo(self.donut, amostra, LIMITE_DE_POSICOES_DO_DECODER),
        }


def _juntar_lote(donut: Donut, itens: list[dict]) -> dict[str, torch.Tensor]:
    maior = max(len(item["ids"]) for item in itens)
    preenchimento = donut.tokenizador.pad_token_id
    entradas, rotulos = [], []
    for item in itens:
        ids = item["ids"]
        falta = maior - len(ids)
        entradas.append([donut.id_da_tarefa, *ids[:-1]] + [preenchimento] * falta)
        rotulos.append(ids + [IGNORAR_NA_PERDA] * falta)
    return {
        "pixel_values": torch.stack([item["pixel_values"] for item in itens]),
        "decoder_input_ids": torch.tensor(entradas),
        "labels": torch.tensor(rotulos),
    }


def treinar(
    donut: Donut,
    amostras: list[Amostra],
    epocas: int,
    tamanho_do_lote: int = 2,
    taxa_de_aprendizado: float = 2e-4,
    passos_maximos: int | None = None,
    semente: int = 0,
    depois_da_epoca: Callable[[int], None] | None = None,
) -> list[float]:
    torch.manual_seed(semente)
    random.seed(semente)
    carregador = DataLoader(
        ConjuntoDeNotas(donut, amostras),
        batch_size=tamanho_do_lote,
        shuffle=True,
        collate_fn=lambda itens: _juntar_lote(donut, itens),
    )
    treinaveis = [p for p in donut.modelo.parameters() if p.requires_grad]
    otimizador = torch.optim.AdamW(treinaveis, lr=taxa_de_aprendizado)
    usa_fp16 = donut.dispositivo.type == "cuda"
    escala = torch.amp.GradScaler(enabled=usa_fp16)
    total_de_passos = epocas * len(carregador)
    agenda = torch.optim.lr_scheduler.LambdaLR(
        otimizador, lambda passo: 1 - FRACAO_DA_QUEDA_DA_TAXA * passo / total_de_passos
    )
    perdas: list[float] = []
    for epoca in range(epocas):
        donut.modelo.train()
        primeiro_passo = len(perdas)
        for lote in carregador:
            lote = {nome: t.to(donut.dispositivo) for nome, t in lote.items()}
            with torch.autocast(
                donut.dispositivo.type, torch.float16, enabled=usa_fp16
            ):
                perda = donut.modelo(**lote).loss
            escala.scale(perda).backward()
            escala.step(otimizador)
            escala.update()
            agenda.step()
            otimizador.zero_grad()
            perdas.append(perda.item())
            if passos_maximos and len(perdas) >= passos_maximos:
                return perdas
        perdas_da_epoca = perdas[primeiro_passo:]
        media = sum(perdas_da_epoca) / len(perdas_da_epoca)
        print(f"época {epoca + 1}/{epocas}  perda média {media:.4f}")
        if depois_da_epoca:
            depois_da_epoca(epoca + 1)
    return perdas


def _limpar_saida(donut: Donut, texto: str) -> str:
    for token in (
        donut.tokenizador.eos_token,
        donut.tokenizador.pad_token,
        TOKEN_DE_TAREFA,
    ):
        texto = texto.replace(token, "")
    return texto.strip()


@torch.inference_mode()
def gerar_de_pixels(
    donut: Donut,
    pixels: torch.Tensor,
    max_tokens: int = LIMITE_DE_POSICOES_DO_DECODER - 1,
) -> list[str]:
    donut.modelo.eval()
    prompt = torch.full((len(pixels), 1), donut.id_da_tarefa, device=donut.dispositivo)
    saida = donut.modelo.generate(
        pixel_values=pixels.to(donut.dispositivo),
        decoder_input_ids=prompt,
        max_new_tokens=max_tokens,
        eos_token_id=donut.tokenizador.eos_token_id,
        pad_token_id=donut.tokenizador.pad_token_id,
        num_beams=1,
        do_sample=False,
    )
    decodificados = donut.tokenizador.batch_decode(saida, skip_special_tokens=False)
    return [_limpar_saida(donut, texto) for texto in decodificados]


def gerar_textos(
    donut: Donut,
    amostras: list[Amostra],
    tamanho_do_lote: int = 4,
    max_tokens: int = LIMITE_DE_POSICOES_DO_DECODER - 1,
) -> list[str]:
    conjunto = ConjuntoDeNotas(donut, amostras)
    textos: list[str] = []
    for inicio in range(0, len(amostras), tamanho_do_lote):
        fim = min(inicio + tamanho_do_lote, len(amostras))
        pixels = torch.stack([conjunto[i]["pixel_values"] for i in range(inicio, fim)])
        textos.extend(gerar_de_pixels(donut, pixels, max_tokens))
    return textos
