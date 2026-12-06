# OCR: avaliação final (S2-05)

Mede o modelo escolhido (R7) em dois conjuntos que **nunca são misturados** num só número: o conjunto de teste sintético e as notas reais ([`ocr-notas-reais.md`](ocr-notas-reais.md)). O sintético mostra o que o modelo aprendeu do gerador; o real mostra o que o app vai encontrar. A diferença entre os dois é a medida do risco de levar o modelo para a rua.

## Comandos

```bash
cd src/ocr
# conjunto de teste sintético (250 notas que não foram usadas no treino nem na escolha das rodadas)
python -m medicao --adaptador ../../weights/ocr/r7 sintetico --pasta ../../data/ocr/v1/test \
    --saida ../../weights/ocr/r7/medicao_teste.json --textos ../../weights/ocr/r7/textos_teste.json

# notas reais (pasta de NOTAS_REAIS_DIR, fora do Git)
python -m medicao --adaptador ../../weights/ocr/r7 real --saida ../../weights/ocr/r7/medicao_real.json
```

O adaptador é lido na CPU por padrão (`--dispositivo`), como na API. No conjunto real o relatório traz **só números agregados**: os textos lidos, que podem conter a chave de acesso de uma compra de verdade, não são gravados nem impressos.

## O que se mede

| Métrica | Como é calculada |
|---|---|
| JSON válido | Fração de notas cuja saída vira uma nota válida no esquema (o avaliador conserta vírgula decimal e minúsculas, como a API). Estrito: sem esses consertos |
| Itens lidos | Descrição **idêntica** à impressa, contando cada item uma vez, sem importar a ordem. A nota inválida perde todos os itens |
| Itens próximos | Descrição a até 2 edições de caracteres |
| Quantidade e unidade certas | Só entre os itens cuja descrição foi lida exatamente |
| Data | Fração das notas que têm data esperada. Foto só de itens, sem data, sai desta conta |
| Chave de acesso | Os 44 dígitos exatos, entre as notas com chave |
| Nota 100% correta | Todos os itens (descrição, quantidade e unidade), nenhum a mais, e a data certa quando existe. A chave fica de fora |

No sintético o relatório quebra os números por tamanho da nota, perfil de degradação e layout. No real, por enquadramento (nota inteira ou só os itens).

## Resultado no conjunto de teste sintético (R7, 02/12/2026)

250 notas do `test` do dataset v1, que não entraram no treino e não foram usadas para comparar as rodadas. CPU do Mac M4, 4,0 s por nota em lotes de 4. Relatório completo em `weights/ocr/r7/medicao_teste.json` (fora do Git).

| Grupo | Notas | JSON válido | Itens lidos | Itens próximos | Quantidade | Unidade | Data | Chave | Nota 100% correta |
|---|---|---|---|---|---|---|---|---|---|
| **Geral** | 250 | 100% | **81%** | 89% | 96% | 100% | 92% | 69% | **57%** |
| 1 a 5 itens | 105 | 100% | 87% | 94% | 96% | 100% | 93% | 76% | 71% |
| 6 a 10 itens | 92 | 100% | 85% | 91% | 96% | 100% | 92% | 68% | 49% |
| 11 a 15 itens | 31 | 100% | 89% | 94% | 98% | 100% | 97% | 68% | 65% |
| 16 itens ou mais | 22 | 100% | 61% | 74% | 94% | 100% | 77% | 36% | 14% |
| Degradação leve | 71 | 100% | 95% | 99% | 99% | 100% | 99% | 83% | 83% |
| Degradação média | 111 | 100% | 94% | 98% | 97% | 100% | 98% | 81% | 63% |
| Degradação forte | 68 | 100% | **44%** | 61% | 88% | 100% | 75% | 34% | 21% |
| Layout A / B / C | 82 / 76 / 92 | 100% | 79% / 80% / 83% | | | | | | 68% / 58% / 47% |

- **Dois números para o mesmo modelo:** na validação (250 notas) a R7 leu 72% dos itens; no teste, 81%. As duas amostras são independentes e nenhuma serviu para escolher hiperparâmetros, então a diferença vem da composição das notas (a validação tem mais notas de degradação forte, 31% contra 27%) e da variação de amostragem. O número a citar é a faixa **72% a 81%** (cerca de 76% nas 500 notas), não o melhor dos dois.
- **Onde o modelo é bom e onde não é:** em foto de degradação leve ou média, 94% a 95% dos itens saem exatos; na degradação forte, 44%. O que o usuário vai fotografar determina em qual dessas colunas o app cai.
- **Nota 100% correta (57%) é bem menor que itens lidos (81%)**: basta um item, uma quantidade ou a data errados. É a medida mais dura, e a que mais se aproxima de "o usuário não precisa corrigir nada".
- **Notas longas** (16 itens ou mais): 61% dos itens, com 22 notas; na validação foram 35% com 18 notas. A amostra é pequena e a diferença mostra o quanto esse número oscila.
- **Quantidade e unidade** (entre itens de descrição certa): 96% e 100%.

O conjunto real ainda não existe; quando existir, o mesmo comando mede as notas reais e o resultado entra aqui, em tabela própria.

## Limitações

- "Itens lidos" é estrita: uma letra trocada é erro. Para o usuário, que corrige item por item na validação, o custo de um item com uma letra errada é menor que o de um item ausente; "itens próximos" mostra essa diferença.
- A foto só de itens, sem data, hoje faz o modelo errar a estrutura (a data é obrigatória no esquema). A API passará a aceitar nota sem data; a medição dessas fotos reflete o comportamento do modelo atual.
- Resultado no real com cerca de 20 notas é indicativo, não estatístico.
