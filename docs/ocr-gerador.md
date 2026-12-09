# OCR: gerador de notas sintéticas

O gerador produz, para cada **semente**, uma nota completa: o conteúdo para desenhar o cupom e o rótulo (JSON) que o modelo deve aprender a ler. A mesma semente sempre gera a mesma nota.

| Etapa | Módulo | Situação |
|---|---|---|
| 1. Conteúdo da nota | [`conteudo.py`](../src/ocr/gerador/conteudo.py) | Pronta |
| 2a. Composição do cupom em texto (3 layouts) | [`cupom.py`](../src/ocr/gerador/cupom.py) | Pronta |
| 2b. Desenho do cupom (fonte, negrito, QR Code) | [`desenho.py`](../src/ocr/gerador/desenho.py) | Pronta |
| 3. Degradações (papel térmico, desfoque) | [`degradacao.py`](../src/ocr/gerador/degradacao.py) | Pronta |
| 4. Lote: imagens + `metadata.jsonl` + manifesto | [`lote.py`](../src/ocr/gerador/lote.py) | Pronta |

## Conteúdo da nota

`gerar_nota(semente, catalogo)` devolve uma `NotaImpressa` com:

- **Mercado e CNPJ fictícios**, sorteados por código, para o cupom parecer real. Não são gravados no rótulo (LGPD, ver [`ocr-esquema.md`](ocr-esquema.md)).
- **Data** entre 01/01/2025 e cerca de 700 dias depois.
- **3 a 30 linhas**, em geral curtas (mediana de 6, 90% até 15), seguindo a distribuição de dez notas reais (de 3 a 23 itens, mediana perto de 7). A quantidade vem de uma distribuição exponencial a partir de 3 itens.
- **Itens**: sorteia primeiro o produto-base, depois uma das suas descrições impressas ([`ocr-catalogo.md`](ocr-catalogo.md)).
- **Quantidades**: embalados saem em inteiros (1 é o mais comum); pesáveis saem em múltiplos de 0,002 kg, como a balança dos mercados. Um pesável pode repetir em várias linhas com pesos diferentes, como nas notas reais.
- **Preços e total**: calculados em `Decimal`, com o total igual à soma das linhas. Existem só para desenhar o cupom.
- **Chave de acesso** de 44 dígitos, montada como a real (UF, ano e mês, CNPJ do mercado, modelo, série, número). O dígito verificador é sorteado, não calculado.

`NotaImpressa.rotulo()` devolve o `Nota` do esquema, **sem preços, total, mercado nem CNPJ**. É o que o Donut aprende a produzir.

## Composição do cupom (layouts)

`compor_cupom(nota, layout, semente)` transforma a nota em uma lista de linhas de texto, já com alinhamento, negrito, escala e o bloco do QR Code. O desenho em imagem vem depois e só posiciona essas linhas.

Os três layouts foram descritos a partir da **estrutura** de três notas reais de mercados diferentes, sem copiar o conteúdo delas:

| | Layout A | Layout B | Layout C |
|---|---|---|---|
| Largura | 60 colunas | 64 colunas | 64 colunas |
| Cabeçalho | à esquerda | centralizado, nome repetido | misto, CNPJ junto da razão social |
| Separadores | tracejados | tracejados | nenhum |
| Linha de item | `001 <EAN> DESC` / `1,000 UN x 4,52   4,52` | igual, com tributo por item `(0,84)` | `01 <EAN 13> DESC` / `1,000Un  4,52  4,52` |
| Total em destaque | negrito | negrito e ampliado | nenhum |
| QR Code | à esquerda, 30%, dados ao lado | à esquerda, às vezes apagado | centralizado, 20% |
| Comprovante de cartão | se pago com cartão | se pago com cartão | não |

Tudo o que não é rótulo (endereço, tributos, Procon, operador, protocolo, comprovante de cartão) é impresso com dados fictícios, porque aparece nas notas reais e o modelo precisa aprender a ignorar. As linhas com CPF são marcadas como sensíveis, para o passo de degradação borrar parte delas, como nas notas reais de teste.

## Desenho do cupom

`desenhar_cupom(cupom, semente)` transforma as linhas em uma imagem limpa, em tons de cinza, e devolve também as **regiões sensíveis** (onde está o CPF) para a etapa de degradação.

- **Fontes versionadas** em `src/ocr/gerador/fontes/`: DejaVu Sans Mono (licença Bitstream Vera/DejaVu) e Fira Mono (SIL OFL 1.1), ambas com negrito e de redistribuição livre. As licenças acompanham os arquivos. Versionar as fontes garante a mesma imagem no Mac, no Colab e na CI.
- A semente sorteia a família e o tamanho da fonte (22 a 28 px). A fonte é **condensada na horizontal** (80% a 85%), como nas impressoras térmicas das notas reais.
- Negrito e escala vêm da composição. O total do layout B sai ampliado e as linhas ao lado do QR Code saem reduzidas.
- O QR Code é gerado com a biblioteca `qrcode` e aponta para a chave de acesso.
- O resultado tem cerca de 700 a 900 px de largura e cresce em altura com o número de itens.

## Degradação: do cupom limpo à foto

`degradar(cupom_desenhado, semente)` devolve uma foto RGB de 900 px de largura, no formato retrato das fotos reais (900 × 1600 nas notas de teste). Todo o sorteio vem da semente, então a mesma semente gera a mesma foto. As etapas, em ordem:

1. **Borrão no CPF** em metade das notas, como nas notas reais de teste.
2. **Tinta desbotada**: força, irregularidade e falhas de impressão sorteadas.
3. **Papel**: tons de branco a creme claro, **dobras horizontais** e **amassados diagonais** como sombra e brilho, sombra no topo e luz levemente quente.
4. **Enquadramento**: o papel ocupa de 62% a 88% da largura, com leve rotação e inclinação (perspectiva), sobre um **fundo escuro texturizado**, como o tecido das fotos reais.
5. **Câmera**: iluminação irregular, desfoque, ruído de sensor e compressão JPEG de qualidade 55 a 90.

Implementada com Pillow e NumPy, sem dependências extras.

### Altura da foto

A largura é fixa em 900 px e a altura cresce com o número de itens, com mínimo de 1600. Nas medições com a distribuição atual, a altura mediana fica em 1200 a 1550 px, e cerca de 30% das notas do layout A passam de 1600 px, chegando a cerca de 2400 px. As notas reais são sempre 9:16, então essas fotos mais altas são mais compridas do que o que o modelo verá no teste. Antes do treino, convém redimensionar ou limitar a altura na entrada do Donut (S1-11).

### Perfis de degradação

Por padrão (`PERFIL_PADRAO`), a degradação é a descrita acima, e as sementes antigas geram exatamente as mesmas fotos. Com `--perfis`, a semente sorteia também um **perfil de severidade**, que muda as faixas de cada efeito. O sorteio usa um gerador próprio, então não altera os outros sorteios da nota.

| | Leve (30%) | Médio (45%) | Forte (25%) |
|---|---|---|---|
| Rotação máxima | 1,5° | 3,5° | 6° |
| Desfoque (raio) | 0,3 a 0,9 | 0,7 a 1,5 | 1,1 a 1,9 |
| Tinta (força) | 0,75 a 0,97 | 0,5 a 0,9 | 0,38 a 0,7 |
| Falhas de impressão | até 1% | até 4% | 2% a 6% |
| Amassados | 0 a 1 | 1 a 4 | 2 a 5 |
| Ruído do sensor | 1 a 3,5 | 3 a 7 | 5 a 9 |
| JPEG (qualidade) | 72 a 92 | 55 a 85 | 40 a 70 |
| Fundo claro (mesa) | nunca | 15% | 30% |

Os perfis também **forçam o formato 9:16**: a foto fica sempre em 900 × 1600, e notas longas ganham um papel mais estreito (letra menor), como numa foto real em que o cupom inteiro precisa caber. O perfil de cada nota vai na coluna `perfil` do manifesto.

## Gerar um lote

```bash
cd src/ocr
python -m gerador.lote --saida ../../data/ocr/v0 --quantidade 50 --semente-inicial 0
```

| Opção | Padrão | Uso |
|---|---|---|
| `--saida` | obrigatória | Pasta do lote. Use `data/`, que o Git ignora |
| `--quantidade` | obrigatória | Número de notas |
| `--semente-inicial` | 0 | A nota `i` usa a semente `semente-inicial + i`. Lotes com faixas de sementes diferentes não repetem notas |
| `--perfis` | desligado | Sorteia um perfil de degradação por nota (ver acima) |
| `--processos` | todos os núcleos | Cada nota é independente, então o resultado é o mesmo com 1 ou com vários processos |

Saída:

```
saida/
  imagens/nota_0000000.jpg   # foto degradada, 900 px de largura, JPEG qualidade 92
  metadata.jsonl             # formato do Donut: file_name + ground_truth
  manifesto.jsonl            # id, semente, layout, perfil, arquivo, sha256, itens, largura, altura
```

Cada linha do `metadata.jsonl` tem o rótulo no formato que o Donut espera:

```json
{"file_name": "imagens/nota_0001000.jpg", "ground_truth": "{\"gt_parse\": {\"data\": \"2026-01-21\", \"itens\": [{\"descricao\": \"LEITE SEMIDESN ELEGE 1L\", \"quantidade\": 3.0, \"unidade\": \"UN\"}], \"chave_acesso\": \"...\"}}"}
```

- O **layout** de cada nota é sorteado pela semente, e as três famílias aparecem em proporção parecida.
- O **manifesto** é a base da divisão em treino, validação e teste (S2-01), que será por id, sem sobreposição.
- O comando **recusa** uma pasta que já tem um lote, para não misturar notas de gerações diferentes.
- Desempenho medido: 40 notas em 3,6 s com 10 núcleos, ou seja, cerca de 5 minutos para 3.000 notas. Cada imagem pesa cerca de 240 KB.

## Exemplo

```python
from gerador.catalogo import carregar_catalogo
from gerador.conteudo import gerar_nota

nota = gerar_nota(42, carregar_catalogo())
nota.rotulo().model_dump_json()
```

## Limitações

- O hash do manifesto garante a integridade do lote gerado, mas a imagem pode variar em bytes entre versões da biblioteca de JPEG. Para reproduzir um dataset, use o arquivo versionado (S2-02), e não a regeneração.
- Quantidades inteiras saem no rótulo como `3.0`. A métrica de avaliação (S2-05) deve comparar números, e não texto.
- A distribuição de itens foi calibrada em apenas dez notas reais, e a de quantidades é uma suposição razoável, não medida.
- Cestas são sorteadas ao acaso: não há combinações típicas (por exemplo, pizza com molho e farinha), como numa compra real.
- A chave de acesso não passa na validação do dígito verificador. O modelo só lê os dígitos, mas um validador externo rejeitaria a chave.
- Mercado e CNPJ fictícios podem, por acaso, coincidir com empresas reais.
