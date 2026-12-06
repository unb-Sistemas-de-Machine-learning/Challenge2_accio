# OCR: registro dos experimentos de treino

Cada rodada de treino do OCR é registrada aqui: o que mudou em relação à anterior, o resultado e o que aprendemos. A ideia é que dê para reconstruir **por que** o modelo está como está, e que as decisões fiquem justificadas por evidência, não por impressão.

Condições comuns a todas as rodadas, salvo indicação: checkpoint `donut-base-finetuned-cord-v2`, LoRA (posto 16) no encoder e no decoder mais as linhas novas do vocabulário, imagem de entrada 1280 × 960, lote 2, GPU Tesla T4 (Colab gratuito), `fp16`, taxa de aprendizado inicial 2e-4. Notas de treino com sementes a partir de 100000 e de validação (20 notas) com sementes a partir de 200000, geradas pelo comando de lote. Detalhes do método em [`ocr-treino.md`](ocr-treino.md).

## Versões do avaliador

| Versão | O que mede | Quando |
|---|---|---|
| **v1 (estrita)** | JSON válido só se passar no esquema sem nenhuma exceção | R1 |
| **v2 (tolerante)** | v1 mais aceitar vírgula decimal (`2,000`), unidade em outra caixa (`Kg`, `kg`) e descartar a chave de acesso quando ela não fecha em 44 dígitos; mantém o número estrito ao lado | R2 em diante |
| **v2 + próximos** | v2 mais `itens_proximos` (descrição com até 2 letras de diferença), só informativa | R3 em diante |

A decisão da S1-11 usa sempre a descrição **exata** (`itens_lidos >= 50%`) e `json_valido >= 90%`.

## Visão geral

| Rodada | Notas de treino | Épocas | Taxa de aprendizado | Tempo | Perda final | JSON válido | Itens lidos | Itens próximos | Data | Chave |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | 50 | 30 | 2e-4 constante | 14,8 min | 0,141 | 5% (v1) | 1% (v1) | n/d | 0% (v1) | 5% (v1) |
| R2 | 200 | 10 | 2e-4 constante | 18,9 min | 0,241 | 90% (estrito 45%) | 38% | 63% | 30% | 30% |
| R3 | 300 | 20 | 2e-4, queda linear até 10% | 59,8 min | 0,208 | 95% (estrito 35%) | **61%** | 82% | 85% | 25% |
| R4 (v1, 250 val.) | 500 | 20 | 2e-4, queda linear até 10% | 101,9 min | 0,083 (último lote) | 94% (estrito 51%) | 49% | 62% | 77% | 30% |
| R5 (v1, 250 val.) | 1.000 | 10 | 2e-4, queda linear até 10% | 107,2 min | 0,068 (último lote) | 96% (estrito 54%) | **54%** | 67% | 52% | 33% |

## R1: primeiro teste (50 notas, 30 épocas)

- **Código:** commit `f66e0c4` (30/11 21:55).
- **O que mudou:** é a rodada inicial.
- **Resultado:** com o avaliador v1, JSON válido 5%, itens lidos 1%. Os dois exemplos que olhamos mostravam o modelo lendo quase tudo certo (`HAMBURGUER BOV PERDIGAO ANGUS 672G` exato, `PAO FRANCES` 2.196).
- **O que aprendemos:** o avaliador estava rejeitando notas lidas quase certas. Três causas: a vírgula decimal que o layout A imprime (`2,000`), a caixa da unidade (`Kg`, `kg`, `Un`) e a chave de acesso de 44 dígitos, que anulava a nota inteira por um dígito errado. Isso levou ao avaliador v2.
- **Limitação:** o modelo se perdeu (sessão do Colab reiniciada) antes da reavaliação, então o resultado de R1 com o avaliador v2 não existe.

## R2: mais dados, menos épocas (200 notas, 10 épocas)

- **Código:** commit `1f22012` (30/11 23:09).
- **O que mudou em relação a R1:** notas de treino 50 → 200; épocas 30 → 10 (mesmo número de exemplos vistos, com quatro vezes mais variedade); avaliador v1 → v2.
- **Resultado:** JSON válido 90% (estrito 45%), itens lidos 38%, itens próximos 63%, data 30%, chave 30%. Pelo critério (90% e 50%), **não atingiu**.
- **O que aprendemos:**
  - Os erros são de poucas letras (`AMRICANA`, `900AL`, `FRALDIHA`): 41% exatas, 55% com até 1 letra de diferença, 64% com até 2.
  - Duas notas inválidas valem 20% dos itens: uma por uma tag quebrada, outra por uma data truncada.
  - Data: nos layouts A e B o dia sai errado quase sempre; no layout C, que imprime a data em formato ISO, acerta.
  - A perda ainda estava em 0,24 e a taxa era constante: **o treino estava curto**, e 10 épocas foi pouco.
- **Decisão (30/11, Ângelo):** mais uma rodada com curva de validação, antes de fechar a S1-11.

## R3: mais treino, curva e taxa decrescente (300 notas, 20 épocas)

- **O que muda em relação a R2:**
  - notas de treino 200 → 300;
  - épocas 10 → 20;
  - taxa de aprendizado com queda linear até 10% do valor inicial (R1 e R2 usaram taxa constante);
  - validação medida a cada 5 épocas (curva de aprendizado dentro de uma rodada);
  - adaptador salvo no Google Drive a cada avaliação e baixado no final;
  - métrica informativa `itens_proximos`.
- **Hipótese:** o treino curto explica a leitura com erros de letra; se for isso, os itens lidos devem subir ao longo das épocas e se aproximar de 50% ou passar.
- **Como lemos o resultado:**
  - Itens lidos subindo e chegando a 50% ou mais: S1-11 fecha com "seguir com o Donut".
  - Subindo, mas com platô abaixo de 50%: seguir mesmo assim só com evidência de que mais dados ou mais épocas resolvem (a S2-03 tem a curva de 500, 1.000 e 2.000 notas).
  - Sem melhora ao longo das épocas: a causa não é treino curto, e é preciso revisar resolução, taxa de aprendizado ou o modelo.
- **Código:** commit `15a315a` (30/11 23:50). Adaptador salvo no Google Drive (`despensa-ocr/s1-11`) e baixado.
- **Resultado:** T4, **59,8 minutos**, 4,6 GB de memória no pico, perda de 13,03 para 0,208. Validação em 20 notas, com o avaliador v2 mais itens próximos: JSON válido 95% (estrito 35%), **itens lidos 61%**, itens próximos 82%, data 85%, chave de acesso 25%. Pelo critério (90% e 50%), **atingiu: seguir com o Donut**.

Curva de aprendizado (validação a cada 5 épocas):

| Época | JSON válido | Itens lidos | Itens próximos | Data |
|---|---|---|---|---|
| 5 | 70% | 28% | 51% | 35% |
| 10 | 100% | 49% | 75% | 45% |
| 15 | 100% | 56% | 81% | 95% |
| 20 | 95% | 61% | 82% | 85% |

- **O que aprendemos:**
  - **A hipótese se confirmou:** o treino curto explicava os erros de R2. Com mais épocas e taxa decrescente, os itens lidos subiram de 38% para 61%, a data de 30% para 85% e o JSON válido de 90% para 95%. O problema não era o formato nem o modelo.
  - **Ainda não convergiu.** Os itens lidos continuam subindo (28%, 49%, 56%, 61%), com ganho menor a cada 5 épocas, e os itens próximos quase estabilizam em 82%. Mais dados e mais épocas ajudam, mas com retorno decrescente; é isso que a S2-03 vai medir com 500, 1.000 e 2.000 notas.
  - **A chave de acesso continua fraca (25%).** São 44 dígitos em texto pequeno, e é opcional no esquema. Vale medi-la em separado na avaliação final (S2-05) e tratar como dado auxiliar, não como garantia.
  - **O JSON estrito caiu** (45% em R2, 35% em R3), porque o modelo passou a copiar o que o cupom imprime (`2,000`, `Kg`). O modo tolerante cobre esses casos, e a normalização é determinística.
  - **A perda oscila** de uma época para outra (lote de 2 e poucas notas), então a curva de validação é a medida confiável, não a perda.
- **Ressalvas honestas:** a validação tem só 20 notas (151 itens), então os 61% têm margem de erro de uns 8 a 10 pontos, e o limite de 50% fica dentro dessa margem. Além disso, olhamos a mesma validação quatro vezes (épocas 5, 10, 15 e 20), e só a escolha do número de épocas dependeu dela. A S2-05 mede com validação e teste de 250 notas cada e, no fim, com as notas reais.
- **Decisão (01/12, critério combinado em 30/11):** a S1-11 fecha com **seguir com o Donut**. As decisões D4 (checkpoint CORD v2) e D5 (plano B) estão resolvidas: D4 confirmada, D5 não foi necessária.

## R4: primeiro ponto da curva no dataset v1 (500 notas, 20 épocas)

- **Código:** commit `8fe5921`, notebook `s2_03_curva_de_aprendizado_kaggle.ipynb` no Kaggle (T4).
- **O que mudou em relação à R3:** o dataset passa a ser o **v1** (fotos 9:16, perfis de degradação leve, média e forte, três layouts) e a validação sobe de 20 para **250 notas**, as mesmas para todos os pontos da curva. Notas de treino: as 500 primeiras da divisão `train`. A R3 **não é comparável** com a R4: dataset, validação e dificuldade mudaram.
- **Resultado:** 101,9 min de treino e 5,3 min de avaliação, 4,6 GB de memória no pico (0,61 s por nota e época, como previsto). Validação em 250 notas: JSON válido 94% (estrito 51%), **itens lidos 49%**, itens próximos 62%, data 77%, chave de acesso 30%.

| Época | JSON válido | Itens lidos | Itens próximos |
|---|---|---|---|
| 10 | 93% | 43% | 59% |
| 20 | 94% | 49% | 62% |

- **O que aprendemos:**
  - **Ainda não convergiu:** os itens lidos subiram de 43% para 49% entre as épocas 10 e 20. Com 250 notas de validação, a margem de erro é de uns 3 pontos, então o ganho é real, mas o limite de 50% do critério da S1-11 fica no limite.
  - **A perda impressa no log era a do último lote** (2 notas), não a média da época, e oscilou bastante (de 0,06 a 1,5). Não indica instabilidade por si só; a partir da R5 o log mostra a média por época.
  - **Sinais de pouca variedade:** perda de treino em 0,08 com 49% de itens lidos na validação sugere que o modelo ajusta bem o que viu e generaliza menos. A R5 e a R6 respondem se mais notas ajudam.
  - **A data (77%) e a chave (30%) estão fracas** no dataset difícil. A análise por campo dos textos gerados está pendente.
- **Pesos:** guardados no Hugging Face como `r4` (S2-02), com o `run.json` da rodada.

## R5: segundo ponto da curva (1.000 notas, 10 épocas)

- **Código:** commit `4d96222`, mesmo notebook, T4.
- **O que mudou em relação à R4:** o dobro de notas (as 1.000 primeiras de `train`, que incluem as 500 da R4) e metade das épocas, com os mesmos 5.000 passos. Validação igual (250 notas).
- **Resultado:** 107,2 min de treino e 5,5 min de avaliação, 4,6 GB de memória. JSON válido 96% (estrito 54%), **itens lidos 54%**, itens próximos 67%, data 52%, chave 33%.

| Época | JSON válido | Itens lidos | Itens próximos | Data |
|---|---|---|---|---|
| 5 | 94% | 46% | 62% | 35% |
| 10 | 96% | 54% | 67% | 52% |

- **O que aprendemos:** dobrar os dados com os mesmos passos deu **+5 pontos em itens lidos** (49% para 54%) e +5 em itens próximos, mas a **data caiu de 77% para 52%**. A análise abaixo mostra que a queda da data vem só do dia, em dois layouts.

## Análise de erros da R4 e da R5 (250 notas de validação)

Feita a partir dos textos gerados (`textos.json`) contra os rótulos; os números por grupo são itens lidos exatamente (R4 / R5).

| Grupo | Itens lidos |
|---|---|
| 1 a 5 itens (96 notas) | 77% / 80% |
| 6 a 10 itens (91 notas) | 58% / 64% |
| 11 a 20 itens (52 notas) | 43% / 50% |
| 21 itens ou mais (11 notas) | 6% / 4% |
| Degradação leve | 71% / 77% |
| Degradação média | 62% / 66% |
| Degradação forte | **21% / 27%** |
| Layout A / B / C | 58% / 60%, 38% / 45%, 50% / 55% |

- **Nota curta lê bem, nota longa não.** Em notas de até 10 itens (três quartos do conjunto) o modelo lê entre 58% e 80% dos itens. Passando de 15 itens a leitura despenca; alinhando por posição na nota, a taxa é de 62% nos itens 1 a 5, 35% nos itens 11 a 15 e quase zero a partir do 16º.
- **O modelo acerta quantas linhas existem, e erra o texto delas.** Nas notas com 16 itens ou mais, o modelo gera em média 22 itens para 23 esperados. Ele não para cedo; falha em ler as linhas do fim. O recorte da imagem na resolução de entrada (720 × 1280 de conteúdo) é legível a olho nu, então a resolução, sozinha, não explica. Duas hipóteses seguem abertas: poucos exemplos longos no treino (só 15 notas de 21 itens ou mais nas 500 da R4, 32 nas 1.000 da R5 e 60 nas 2.000 da R6) e dificuldade do decoder com sequências longas. A R6 testa a primeira.
- **A degradação forte pesa muito.** Com perfil forte a leitura cai para 21% a 27%, contra 71% a 77% no leve. Falta saber se o perfil forte é mais duro que as fotos reais; as notas reais da S2-04 dirão.
- **A queda da data na R5 é do dia.** Das datas erradas da R5, 100 de 111 acertaram o ano e 92 o mês; só o dia estava errado, concentrado nos layouts A e B (42 e 39 notas, contra 5 e 5 na R4). Nesses layouts o dia vem logo antes da hora (`28/08/2026 14:07:33`), e os dias gerados (`01`, `03`, `06`, `07`) parecem vir da parte da hora. A data aprende tarde: na R3 ela só passou de 45% para 95% entre as épocas 10 e 15. É coerente com a R5 ter só 10 épocas.
- **Uma data com dígito inválido derruba a nota inteira.** Notas cujo texto gerado tem `dia fora do intervalo` ou mês inválido viram "inválidas" e perdem todos os itens. Na API isso viraria `422` por um dígito de data errado, e o usuário confirma a data na tela de validação de qualquer jeito. Proposta, a decidir: tratar data inválida como ausente (campo `data` opcional no parser) e manter os itens. Seria uma mudança do avaliador (v3), a ser registrada como feita depois de ver os resultados, como na v2.
- **Quantidade e unidade:** entre os itens com descrição exata, a unidade está certa em 99% a 100% e a quantidade em 85% a 87%. Os erros de quantidade são, em geral, de peso com três casas decimais.
- **Chave de acesso:** das notas em que o modelo gerou uma chave com 44 dígitos, ele acertou em média 41,8 (R4) e 42,3 (R5) dígitos. A chave "exata" acerta só 30% a 33%, mas **quase todas erram por um ou dois dígitos**. Isso permite a detecção de nota repetida por chave aproximada (tolerância de poucos dígitos) na S2-07.
- **Saídas inválidas** (R4: 15 de 250; R5: 10 de 250): na maioria, estrutura incompleta (o texto termina antes de fechar as tags) ou data impossível.

## R6: terceiro ponto da curva (2.000 notas, 5 épocas)

- **Código:** commit `4d96222`, mesmo notebook, T4.
- **O que mudou em relação à R5:** o dobro de notas (as 2.000 de `train`) e metade das épocas, com os mesmos 5.000 passos. Validação igual (250 notas).
- **Resultado:** 93,8 min de treino e 5,5 min de avaliação, 4,6 GB de memória. Perda de 13,15 para 0,379. JSON válido 97% (estrito 60%), **itens lidos 56%**, itens próximos 69%, data 79%, chave de acesso 37%.

### Curva de aprendizado (mesmos 5.000 passos e mesma validação)

| Notas de treino | JSON válido | Itens lidos | Itens próximos | Data | Chave |
|---|---|---|---|---|---|
| 500 (R4) | 94% | 49% | 62% | 77% | 30% |
| 1.000 (R5) | 96% | 54% | 67% | 52% | 33% |
| 2.000 (R6) | 97% | 56% | 69% | 79% | 37% |

- **Mais dados ajudam cada vez menos:** +5 pontos de 500 para 1.000 notas e +2 de 1.000 para 2.000 (a margem de erro com 250 notas é de uns 3 pontos). Dobrar de novo não deve passar de 58% a 60%. O ganho que falta não está na quantidade de notas.
- **A data voltou a 79%** (o problema do dia da R5 sumiu), e só 5 notas saíram inválidas (R5: 10).

## Análise de erros da R6 e a causa das notas longas

| Grupo | R5 | R6 |
|---|---|---|
| 1 a 5 itens | 80% | 82% |
| 6 a 10 itens | 64% | 67% |
| 11 a 20 itens | 50% | 53% |
| 21 itens ou mais | 4% | 4% |
| Degradação leve / média / forte | 77% / 66% / 27% | 79% / 70% / 27% |

- **A hipótese "faltam exemplos longos" caiu.** A R6 viu 60 notas de 21 itens ou mais (o dobro da R5) e a leitura dessas notas continuou em 4%.
- **Causa provável: o tamanho do texto na foto.** O gerador encaixa o cupom inteiro na foto de 900 × 1600. Um cupom de 3 itens ocupa cerca de 80% da largura da foto; um de 22 itens, cerca de 50%, então o texto fica uns 40% menor. Na entrada do modelo (1280 × 960) esse texto fica com poucos pixels por letra. É coerente com os números por tamanho, sem a degradação forte (itens lidos): até 10 itens, 92% (leve) e 80% (média); 11 a 15 itens, 84% e 74%; 16 itens ou mais, 23% e 30%. Nas notas longas o primeiro item já sai errado, então não é um problema de "cansar" no fim da sequência.
- **A degradação forte continua em 27%** em qualquer tamanho (3% nas notas longas). A conta é a mesma: o texto pequeno e borrado perde a legibilidade.
- **Quantidade e unidade** seguem como na R5 (quantidade certa em 86% dos itens com descrição exata, unidade em 100%). **Chave:** 41,8 de 44 dígitos certos em média, então a chave aproximada serve para detectar nota repetida.
- **Nota:** esta causa é uma inferência (a imagem e os números apontam para ela), ainda sem teste direto. O teste é treinar com resolução maior e comparar por tamanho de nota.

## R7: resolução de entrada maior (1792 × 1344)

- **Código:** commit `c8b5a2c`, mesmo notebook (`RODADA = "R7"`), T4. O tamanho de entrada é um parâmetro da rodada, gravado no `run.json` e em `entrada.json` ao lado do adaptador, e a inferência o lê de lá ([`ocr-treino.md`](ocr-treino.md)).
- **O que mudou em relação à R6:** só a resolução de entrada, de 1280 × 960 para 1792 × 1344 (altura × largura). Mesmas 2.000 notas, 5 épocas, lote 2, semente e validação (250 notas). O encoder passa a gerar 2.352 vetores (56 × 42) em vez de 1.200 (40 × 30).
- **Resultado:** 185,9 min de treino (R6: 93,8) e 6,9 min de avaliação; 8,6 GB de memória na T4 (R6: 4,6). Perda de 12,61 para 0,072.

| Métrica (250 notas de validação) | R6 (1280 × 960) | R7 (1792 × 1344) |
|---|---|---|
| JSON válido | 97% | 98% |
| JSON estrito | 60% | 85% |
| Itens lidos | 56% | **72%** |
| Itens próximos | 69% | 82% |
| Quantidade certa (itens com descrição exata) | 85% | 94% |
| Data | 79% | 92% |
| Chave de acesso exata | 37% | 70% |
| Notas com todos os itens e a data certos | 36% (90) | 59% (148) |

### Análise por grupo (itens lidos, R6 para R7)

| Grupo | R6 | R7 | Notas |
|---|---|---|---|
| 1 a 5 itens | 82% | 91% | 96 |
| 6 a 10 itens | 67% | 81% | 91 |
| 11 a 15 itens | 57% | 74% | 45 |
| 16 a 20 itens | 37% | 64% | 7 |
| 21 itens ou mais | 4% | 23% | 11 |
| **16 itens ou mais** | **14%** | **35%** | 18 (420 itens) |
| Degradação leve | 79% | 90% | 57 |
| Degradação média | 70% | 90% | 116 |
| Degradação forte | 27% | 40% | 77 |
| Layout A / B / C | 62% / 47% / 58% | 74% / 63% / 76% | 95 / 75 / 80 |

Por posição na nota, a leitura passou de 66% para 79% (itens 1 a 5), 54% para 72% (6 a 10), 35% para 60% (11 a 15), 5% para 30% (16 a 20) e 0% para 16% (21 em diante).

### A causa se confirmou?

- **Em boa parte, sim.** O critério era levar os itens lidos nas notas de 16 itens ou mais a 30% ou mais, sem piorar as curtas. Nesse grupo a leitura foi de 14% para **35%**, e as curtas melhoraram em vez de piorar. O "4%" citado no plano da R7 era o do grupo de **21 itens ou mais**; nele a R7 chegou a **23%**, abaixo dos 30%. O critério passa para 16 ou mais e não passa para 21 ou mais.
- **O ganho não ficou só nas notas longas.** Todos os grupos subiram (curtas +9 pontos, médias +14, 16 a 20 itens +27), e a data e a chave também. Mais pixels por letra ajudam o modelo em geral; as notas longas, que tinham o texto menor, ganham mais em termos relativos. A resolução, portanto, explica boa parte da perda nas notas longas, mas não toda: nas de 21 itens ou mais, 77% dos itens continuam errados, e a degradação forte segue em 40%.
- **Notas com ganho:** por nota, 120 melhoraram, 6 pioraram e 124 ficaram iguais, o que torna o ganho global (+15,5 pontos em itens lidos) bem acima do acaso. O resultado por grupo de notas longas, em compensação, tem só 18 notas e vale como indicação.
- **Chave de acesso:** a chave exata foi de 93 para 176 notas; as sem chave (leitura de tamanho errado, descartada) caíram de 93 para 33. Entre as 35 com 44 dígitos e algum errado, 24 (69%) estão a até 4 dígitos da certa (R6: 58%), então a tolerância de 4 da nota repetida (S2-07) continua adequada.
- **Saídas inválidas:** 6 de 250 (R6: 7), a maioria por estrutura incompleta.
- **Limites:** uma rodada por configuração, com uma só semente; sem repetir, não dá para separar o efeito da resolução da variação do treino. A R7 ainda não foi medida em fotos reais (S2-04 e S2-05).

### Custo no deploy (CPU do Mac M4, 6 notas da validação)

| | R6 | R7 |
|---|---|---|
| Tempo por nota (3 notas curtas) | 1,7 a 2,0 s | 2,7 a 3,6 s |
| Tempo por nota (3 notas de 16 a 22 itens) | 3,6 a 4,5 s | 4,7 a 5,9 s |
| Média das 6 | 3,0 s | 4,2 s |
| Memória com o modelo carregado | 1,8 GB | 1,8 GB |
| Memória depois de ler notas | 3,2 GB | 4,0 a 4,2 GB |

- **A R7 custa cerca de 40% mais tempo e 1 GB a mais de memória** (os pesos são do mesmo tamanho; o que cresce são as ativações do encoder). Limitar a 2 threads não mudou o tempo no Mac (4,4 s).
- **Consequência para a D11:** uma EC2 de 4 GB não comporta a R7 (4,2 GB só do OCR) e já não comportaria a R6 (3,2 GB mais API, Postgres e cross-encoder). O tempo em uma CPU de 2 vCPU x86 será maior que o do Mac; isso é uma estimativa e será medido na S3-11.

### Decisão proposta

Adotar a **R7 como modelo final do OCR** e usar uma **EC2 de 8 GB** (por exemplo `t3.large`) nos testes e na demonstração, desligada no resto do tempo. Alternativa que não recomendo: manter a R6 e a EC2 de 4 GB, o que não resolve a memória e perde 16 pontos de itens lidos. Decisão de arquitetura, a registrar no Docs depois da confirmação do grupo.

## Plano da curva de aprendizado: R4, R5 e R6 (S2-03)

- **O que muda:** o treino passa para o dataset v1 da S2-01 ([`ocr-dataset.md`](ocr-dataset.md)): fotos em 9:16 (900 × 1600), perfis de degradação (leve, médio e forte) e divisão com 250 notas de validação e 250 de teste, sem sobreposição. A validação passa de 20 para 250 notas, o que reduz a incerteza dos números.
- **Plano (decisão de 01/12):** três rodadas no Kaggle com o mesmo número de passos (5.000, lote 2): R4 com 500 notas e 20 épocas, R5 com 1.000 e 10, R6 com 2.000 e 5. O quarto ponto da curva é a R3 (300 notas), que usou o dataset da S1-11 e outra validação; serve de referência, não de comparação direta.
- **Por que os mesmos passos:** com 20 épocas em todas, a R6 levaria cerca de 6h40 e não caberia numa sessão. O efeito de menos épocas com mais dados fica registrado como limitação da curva.
- **Tempo estimado:** cerca de 0,6 s por nota e época na T4 (R3), mais a avaliação das 250 notas.
- **Registro:** o `run.json` de cada rodada tem os números; o resumo de cada uma entra aqui, no mesmo formato das anteriores, quando o resultado chegar.

