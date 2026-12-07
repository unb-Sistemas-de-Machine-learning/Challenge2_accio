# OCR: avaliação final (S2-05)

Mede o modelo escolhido (R7) em dois conjuntos que **nunca são misturados** num só número: o conjunto de teste sintético e as notas reais ([`ocr-notas-reais.md`](ocr-notas-reais.md)). O sintético mostra o que o modelo aprendeu do gerador; o real mostra o que o app vai encontrar. A diferença entre os dois é a medida do risco de levar o modelo para a rua.

## Comandos

```bash
cd src/ocr
# uma vez: a medição roda o modelo, e o requirements-treino.txt não fixa o PyTorch (o Kaggle já o traz)
.venv/bin/pip install torch -r requirements-treino.txt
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

## Resultado nas notas reais (R7, 07/12/2026)

**13 notas, 106 itens**, fotografadas com celular e recebidas pelo WhatsApp. Dez mostram a nota inteira e três só o trecho dos itens. CPU do Mac M4, **15 s por nota**. Relatório agregado em `weights/ocr/r7/medicao_real.json`, fora do Git.

**Como foram anotadas:** só pelo Ângelo, sem conferência por uma segunda pessoa e sem borrar os dados pessoais. As fotos ficam apenas no computador dele (ver [`ocr-notas-reais.md`](ocr-notas-reais.md)).
- **5 notas** foram digitadas do zero, olhando a foto.
- **8 notas** foram **pré-anotadas**: o modelo escreveu a leitura como rascunho, e o Ângelo corrigiu olhando a foto. Fizemos assim para caber no prazo.

| Grupo | Notas | JSON válido | Itens lidos | Itens próximos | Quantidade | Unidade | Data | Chave | Nota 100% correta |
|---|---|---|---|---|---|---|---|---|---|
| **Geral** | 13 | 69% | 52% | 69% | 87% | 98% | 46% | 56% | 15% |
| **Digitadas do zero** | 5 | 60% | **15%** | **51%** | 83% | 100% | 0% | 33% | 0% |
| Pré-anotadas pelo modelo | 8 | 75% | 73% | 79% | 88% | 98% | 75% | 67% | 25% |
| Nota inteira | 10 | 80% | 68% | 80% | 87% | 98% | 60% | 62% | 20% |
| Só os itens | 3 | 33% | 0% | 32% | 0% | 0% | 0% | 0% | 0% |

### O viés da pré-anotação

A medição roda o mesmo modelo que escreveu o rascunho, e ele devolve a mesma leitura. Todo erro que escapou da correção conta como acerto. A tabela mostra que isso pesou:
- **Entre notas inteiras**, o modelo acerta 43% dos itens exatos nas digitadas (6 de 14) e 81% nas pré-anotadas (54 de 67).
- **Na data:** nas 6 pré-anotadas com data lida, a anotação é idêntica à do modelo. Nas 3 digitadas, o modelo erra a data por 10 a 21 dias.

Por isso **o número de referência é o das notas digitadas do zero: 15% de itens exatos e 51% próximos**, com só 5 notas. O das pré-anotadas é um **teto**, não uma medida. Para uma medida limpa, as próximas notas precisam ser digitadas sem o rascunho do modelo e conferidas por uma segunda pessoa.

### Falhas mais comuns

Analisadas nota a nota só com números, sem copiar o conteúdo:

1. **Foto só dos itens:** 2 das 3 não viraram JSON válido. Numa delas, o modelo gerou até o limite de 766 tokens sem fechar a estrutura. O gerador sintético sempre desenha o cupom inteiro, então esse enquadramento está fora do que o modelo viu no treino.
2. **Uma ou duas letras erradas:** nas notas digitadas, 14 dos 29 itens saíram a até 2 edições do impresso, contra só 6 idênticos. Para o usuário, que revisa item por item na tela de Validação, isso é uma correção de uma letra, não um item a digitar do zero.
3. **Data errada** nas três notas digitadas que tinham data, com 10, 11 e 21 dias de diferença. O padrão sugere um dígito lido errado no papel térmico desbotado.
4. **Itens a mais ou a menos:** numa nota de 27 itens o modelo leu 20; em outras duas, devolveu 9 e 10 itens para 7 e 8 impressos, repetindo linhas parecidas.
5. **Unidade fora do esquema:** duas notas imprimem `PC` (peça). O esquema só conhece 7 unidades e anotamos `UN`. O gerador nunca produziu `PC`.

### O que isso diz sobre o modelo

- **Há uma distância clara entre sintético e real.** Na referência limpa, os itens exatos caem de 81% para 15% e os próximos, de 89% para 51%. Mesmo no teto, das pré-anotadas, a queda é para 73%. O modelo aprendeu o formato do cupom e lê bem quando a foto se parece com o gerador. O erro típico é de caractere e de data, não de estrutura, exceto nas fotos só dos itens.
- **Próximo passo (trabalho futuro, S3-07):** aproximar o gerador das fotos reais, com fotos de celular, recortes só dos itens, sombra, fundo e a unidade `PC`. Outra opção é treinar com algumas notas reais anotadas, sempre **separadas** das de teste. A DAG `qualidade_ocr` (S3-06), alimentada pelas correções feitas na tela de Validação, é a fonte natural desses exemplos.
- **No app, o OCR é um rascunho.** Nada entra na despensa sem o usuário confirmar item por item, como foi decidido desde o início. Com os números acima, essa confirmação é indispensável.
- **Tempo:** 15 s por nota na CPU, contra 4 s no sintético. A diferença vem das leituras longas: notas de até 27 itens e a nota em que o modelo entrou em laço até o limite de tokens. Na GPU do Mac (MPS), lotes de 4 fotos com leituras desse tamanho esgotaram a memória, por isso a medição foi feita na CPU, como na API.

## Limitações

- "Itens lidos" é estrita: uma letra trocada é erro. Para o usuário, que corrige item por item na validação, o custo de um item com uma letra errada é menor que o de um item ausente; "itens próximos" mostra essa diferença.
- A foto só de itens, sem data, hoje faz o modelo errar a estrutura (a data é obrigatória no esquema). A API passará a aceitar nota sem data; a medição dessas fotos reflete o comportamento do modelo atual.
- Resultado no real com **13 notas** (106 itens), das quais só 5 foram digitadas sem o rascunho do modelo. Todas foram anotadas e conferidas por uma única pessoa. O resultado é indicativo, não estatístico: um erro de anotação não conferido aparece como erro do modelo, e um erro do modelo aceito na correção aparece como acerto.
