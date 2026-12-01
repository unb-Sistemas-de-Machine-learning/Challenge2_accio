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

## Limitações

- Uma foto por vez, sem fila: duas notas simultâneas disputam a CPU.
- Os números de tempo são de um Mac; a memória e o tempo na nuvem ainda não foram medidos.
