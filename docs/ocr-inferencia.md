# OCR: inferência (S2-06)

O módulo [`src/ocr/inferencia`](../src/ocr/inferencia/) lê a foto de uma nota com o Donut treinado e devolve o JSON validado. A API usa este módulo; o código de treino, a avaliação e o serviço compartilham o mesmo formato e o mesmo parser (`treino/formato.py`), então a saída que se mede no treino é a que a API entrega.

## Como funciona

1. **Carga (uma vez):** monta o modelo base `naver-clova-ix/donut-base-finetuned-cord-v2` com o vocabulário estendido (as tags do nosso formato), aplica o adaptador LoRA baixado do Hugging Face ([`ocr-artefatos.md`](ocr-artefatos.md)) e **mescla** o adaptador nos pesos. Depois da mescla o modelo é um Donut comum, sem a camada extra do LoRA, e a inferência fica um pouco mais leve.
2. **Leitura (por foto):** redimensiona a imagem como no treino, gera o texto com decodificação gulosa e passa pelo parser. O resultado traz a nota validada (ou `None`), o texto bruto, o motivo da invalidez e o tempo gasto.
3. **Saída inválida não vira erro 500:** o modelo pode gerar um texto que não forma uma nota (acontece, ver a taxa de JSON válido em [`ocr-experimentos.md`](ocr-experimentos.md)). O leitor devolve o motivo e o texto bruto, e a API responde `422 nota_ilegivel`.

## Teste na linha de comando

```bash
cd src/ocr
python -m artefatos baixar-pesos --versao r3 --destino ../../weights/ocr/r3
python -m inferencia --adaptador ../../weights/ocr/r3 --dispositivo cpu --imagens foto1.jpg foto2.jpg
```

Sem `--dispositivo`, usa CUDA, depois MPS (GPU do Mac) e por último a CPU. O comando imprime o JSON de cada foto, o tempo por nota e a média.

## Na API (`POST /ocr`)

A API carrega o modelo **uma vez, na subida**, quando a variável `OCR_REVISAO` está definida (por exemplo `r3`, a tag dos pesos no Hugging Face). Sem ela, `POST /ocr` responde `501` com a orientação; com `MOCK=1`, responde o exemplo do contrato e não carrega nada.

| Variável | Para quê | Padrão |
|---|---|---|
| `OCR_REVISAO` | Tag dos pesos no Hugging Face. Ligar o OCR real | vazio (desligado) |
| `OCR_PASTA_DOS_PESOS` | Onde guardar os pesos baixados | `pesos-ocr` |
| `HF_USUARIO`, `HF_TOKEN` | Baixar o adaptador (token só de leitura) | ver `ocr-artefatos.md` |

- Se a pasta já tem os pesos da revisão pedida (marcador `.revisao`), não baixa de novo. Trocar de rodada é mudar `OCR_REVISAO`.
- Uma leitura por vez (trava), para duas fotos simultâneas não dobrarem memória e tempo.
- O tempo da leitura vai no cabeçalho `X-Tempo-Do-Ocr-Segundos`.
- Respostas: `200` com o JSON da nota; nome ou quantidade não lidos podem vir como `null` para revisão pelo usuário; `415` se não for JPEG, PNG nem WebP; `422 imagem_invalida` se o arquivo não for uma imagem legível; `422 nota_ilegivel` se data, unidade ou estrutura não puderem ser interpretadas.

Rodar local, com o ambiente de treino instalado (`torch`, `transformers`, `peft`):

```bash
cd src/api
PYTHONPATH=../ocr OCR_REVISAO=r3 uvicorn app.main:app --port 8000
curl -F "imagem=@foto.jpg;type=image/jpeg" localhost:8000/ocr
```

A imagem Docker da API ainda **não** inclui `torch` nem o código do OCR; isso faz parte da etapa S3-08. O endpoint `POST /notas` já chama este serviço quando a API está configurada com o OCR real.

O treino mantém os rótulos completos. Na inferência, se o Donut não produzir nome ou quantidade de um item, o adaptador de formato preserva o item com o campo ausente como `null`. A API grava esses valores no rascunho; a Despensa exige que o usuário complete os campos antes de confirmar. Uma unidade inválida ou ausente ainda torna a leitura ilegível.

## Medição (01/12/2026, adaptador `r3`, fotos da validação do dataset v1)

| Dispositivo | Carga do modelo | Tempo por nota | Memória (pico) |
|---|---|---|---|
| MPS (GPU do Mac M4) | 4,2 s | 1,2 a 2,0 s | não medida |
| CPU (Mac M4, 10 núcleos, float32) | 2,7 s | 1,8 a 2,9 s (média 2,3 s em 4 notas) | **2,9 GB** |

Leitura qualitativa das 3 primeiras fotos: duas leram os itens quase certos (uma diferença típica de OCR, "UVA PTSA" no lugar de "UVA PTA S") e uma saiu inválida (`estrutura incompleta`). Isso é o adaptador da R3, treinado com o dataset antigo; não é a métrica final.

## O que isso muda para a infraestrutura

- **Memória:** o OCR sozinho usa cerca de 2,9 GB em float32. Uma EC2 de 4 GB (D11) não comporta Donut, Postgres, a API e o cross-encoder juntos. Duas saídas: uma instância de 8 GB, ou reduzir o modelo (bfloat16 ou quantização), o que precisa ser medido contra a perda de acerto.
- **Velocidade:** 2,3 s foi num Mac de 10 núcleos. Numa EC2 de 2 vCPUs o tempo tende a ser várias vezes maior; deve ser remedido na instância real (S3-11). O app precisa mostrar "lendo sua nota" durante a espera.
- **Os pesos não entram na imagem Docker.** A API baixa o adaptador na subida, com a versão fixada por variável.

## Verificação na API

Com a API de pé e `OCR_REVISAO=r3` (adaptador baixado do Hugging Face na subida), `POST /ocr` com fotos da validação do v1: `200` em 2,4 s e 1,2 s, com o tempo no cabeçalho; uma terceira foto saiu com data inválida e a API respondeu `422 nota_ilegivel` com o motivo; um PDF recebeu `415`. Com o adaptador antigo da R3; a medição final virá com os pesos da melhor rodada.

## Limitações

- **Marcador `<unk>`.** Quando o modelo gera um caractere fora do vocabulário, o texto sai com `<unk>` (visto em 07/12: "LENTILHA T1" lida como "LENTILHA T<unk>"). A API remove o marcador antes de mostrar o item; o caractere se perde e o usuário o corrige na revisão.

- Uma foto por vez, sem fila: duas notas simultâneas disputam a CPU.
- Os números de tempo são de um Mac; a memória e o tempo na nuvem ainda não foram medidos.

## Medição com a R6 e a R7 (02/12/2026, CPU do Mac M4, 6 notas da validação)

| Adaptador | Entrada | Tempo por nota | Memória (modelo carregado → depois de ler) |
|---|---|---|---|
| `r6` | 1280 × 960 | 1,7 a 2,0 s (curtas), 3,6 a 4,5 s (longas) | 1,8 GB → 3,2 GB |
| `r7` | 1792 × 1344 | 2,7 a 3,6 s (curtas), 4,7 a 5,9 s (longas) | 1,8 GB → 4,2 GB |

A resolução vem do arquivo `entrada.json` que acompanha o adaptador; pesos sem esse arquivo (r3 a r6) usam 1280 × 960. Com `OCR_REVISAO=r7` a API baixa o adaptador com o arquivo e prepara a imagem como no treino. A R7 não cabe numa EC2 de 4 GB; ver a decisão proposta em [`ocr-experimentos.md`](ocr-experimentos.md) (D11).
