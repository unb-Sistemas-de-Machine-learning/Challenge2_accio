# OCR: dataset sintético v1 e divisão em treino, validação e teste

O dataset do OCR é gerado pelo [gerador de notas](ocr-gerador.md) e dividido em três partes que **nunca compartilham nota**. O comando que gera as divisões também verifica, ao final, que não houve vazamento.

## Por que dividir por semente e verificar vazamento

Medir o modelo em notas que ele já viu no treino dá um número inflado. Como cada nota nasce de uma semente, o risco não está na imagem copiada, e sim em notas **diferentes** que carregam o mesmo conteúdo por acaso (a mesma lista de itens, ou a mesma chave de acesso). Por isso a divisão tem duas defesas:

1. **Faixas de sementes separadas.** Cada divisão sorteia só dentro da sua faixa, então ids e sementes nunca se repetem entre divisões.
2. **Escolha que pula colisões.** Antes de gerar, cada semente candidata de validação e de teste é comparada com o que já entrou nas divisões anteriores. Se a chave de acesso ou a lista de itens já apareceu, a semente é descartada e a próxima é usada.

Depois de gerar, o verificador **relê os arquivos do disco** (e não a memória) e confere, entre cada par de divisões: ids, sementes, hash das imagens, chaves de acesso e lista de itens (a ordem dos itens não importa). Também confere se cada imagem do manifesto existe e tem o hash registrado.

| Divisão | Pasta | Semente inicial | Uso |
|---|---|---|---|
| Treino | `train` | 1.000.000 | Ajuste do modelo (S2-03) |
| Validação | `validation` | 2.000.000 | Curva de aprendizado e escolha de configuração |
| Teste | `test` | 3.000.000 | Medida final no conjunto sintético (S2-05); não se usa para escolher parâmetros |

Outras faixas já em uso e que não se misturam com o v1: sementes a partir de 100000 (treino do teste rápido, S1-11) e de 200000 a 200019 (validação do teste rápido).

Notas reais **não entram** em nenhuma divisão. Elas são o teste real separado (S2-04 e S2-05).

## Variedade de aparência

O v1 usa os **perfis de degradação** do gerador (leve 30%, médio 45%, forte 25%, ver [`ocr-gerador.md`](ocr-gerador.md)), além dos 3 layouts, 2 famílias de fonte, 7 tamanhos e das abreviações do catálogo. A variedade pesa mais do que a quantidade: a meta é cobrir da foto limpa à foto ruim, com rotação, desfoque, tinta desbotada, falhas de impressão, papel amassado e fundo claro ou escuro.

- Todas as fotos do v1 têm **900 × 1600** (9:16), como as notas reais. Em notas longas o papel fica mais estreito e a letra menor.
- O perfil de cada nota vai no manifesto, para a S2-05 medir o acerto **por perfil** (o esperado é acerto menor no forte).
- Os perfis são suposições razoáveis sobre as notas reais borradas, não medidas. O teste real (S2-04) mostrará se a faixa forte é parecida demais, ou de menos, com a realidade.

## Como gerar e verificar

```bash
cd src/ocr
python -m gerador.dataset gerar --saida ../../data/ocr/v1 --versao v1 \
  --treino 2000 --validacao 250 --teste 250
python -m gerador.dataset verificar --saida ../../data/ocr/v1
```

Gere o dataset oficial **depois** de commitar o gerador: o `dataset.json` grava o commit do código, e um commit com alterações pendentes não reproduz o dataset.

Exemplo real, o v1 (Mac M4 com 10 núcleos, 3 min 27 s, 533 MB):

```
Dataset v1 gerado em ../../data/ocr/v1
Verificação ok: divisões sem sobreposição
```

| | Treino | Validação | Teste |
|---|---|---|---|
| Notas | 2.000 | 250 | 250 |
| Sementes | 1.000.000 a 1.001.999 | 2.000.000 a 2.000.249 | 3.000.000 a 3.000.249 |
| Perfil leve / médio / forte | 594 / 869 / 537 | 57 / 116 / 77 | 71 / 111 / 68 |
| Layout A / B / C | 665 / 693 / 642 | 95 / 75 / 80 | 82 / 76 / 92 |
| Itens por nota (mediana, máximo) | 6, 30 | 7, 30 | 6, 30 |

Todas as 2.500 imagens têm hash diferente e 900 × 1600 px. O v1 foi gerado com o commit `c4096db` do gerador.

## Formato em disco

```
v1/
  dataset.json          # versão, commit do gerador, faixas e hash do manifesto
  manifesto.jsonl       # todas as notas, com a coluna "divisao"
  train/  validation/  test/
    imagens/nota_1000000.jpg
    metadata.jsonl      # formato do Donut (file_name + ground_truth com gt_parse)
    manifesto.jsonl     # id, semente, layout, perfil, arquivo, sha256, itens, largura, altura
```

Cada divisão segue o formato `imagefolder` do Hugging Face (`metadata.jsonl` ao lado de `imagens/`), que é o que o treino lê e o que a S2-02 vai publicar. No manifesto global, `arquivo` é o caminho a partir da raiz do dataset (`train/imagens/...`).

**Curva de aprendizado (S2-03).** Os subconjuntos de 500, 1.000 e 2.000 notas são os **primeiros N registros** do `metadata.jsonl` de `train`. Eles são aninhados: o de 500 está dentro do de 1.000, o que torna as curvas comparáveis.

## Limitações

- O dataset é guardado fora do Git; a distribuição e o número de versão ficam para a S2-02.
- A imagem pode variar em bytes entre versões da biblioteca de JPEG. Para reproduzir um dataset, use o arquivo versionado, e não a regeneração.
- A verificação de itens iguais é exata (descrição, quantidade e unidade). Notas com listas parecidas, mas não idênticas, não são consideradas vazamento.
