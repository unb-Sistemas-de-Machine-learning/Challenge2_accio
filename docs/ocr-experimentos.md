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
| R3 | 300 | 20 | 2e-4, queda linear até 10% | em curso | | | | | | |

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
- **Resultado:** a preencher depois da rodada.
