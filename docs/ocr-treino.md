# OCR: formato de saída, avaliação e teste rápido do Donut (S1-11)

O Donut lê a imagem do cupom e **gera texto**, não JSON. Este documento descreve como o nosso JSON vira texto e volta, como medimos o resultado e qual critério decide se seguimos com o Donut.

## Formato gerado pelo modelo

O rótulo é serializado em tags, no código [`treino/formato.py`](../src/ocr/treino/formato.py):

```
<s_data>2026-01-21</s_data>
<s_itens>
  <s_descricao>LEITE INT PARM 1L</s_descricao><s_quantidade>1</s_quantidade><s_unidade>UN</s_unidade>
  <sep/>
  <s_descricao>BANANA PRATA kg</s_descricao><s_quantidade>0.512</s_quantidade><s_unidade>KG</s_unidade>
</s_itens>
<s_chave_acesso>53251184...</s_chave_acesso>
```

(Sem quebras de linha na sequência real.) Decisões:

- **Os campos aparecem na ordem de leitura do cupom** (descrição, quantidade, unidade), e não em ordem alfabética.
- **Itens separados por `<sep/>`.** Uma nota com um único item continua sendo uma lista. O conversor genérico do Donut transforma lista de um item em objeto, o que esconderia erros, e por isso escrevemos o nosso.
- **Quantidades inteiras saem sem `.0`** (`3`, e não `3.0`), com menos tokens para o modelo errar. A avaliação compara números.
- Cada tag é um **token especial** do tokenizador (`tokens_especiais()`), e o prompt da tarefa é `<s_nota>`.

## O que é "JSON válido"

Uma saída é válida quando todas as condições valem: tem `data` e `itens`; cada item tem descrição, quantidade e unidade; e o conjunto passa no esquema Pydantic ([`ocr-esquema.md`](ocr-esquema.md)), com data ISO, quantidade numérica maior que zero e unidade entre as 7 permitidas. Saída truncada, tag faltando ou unidade inventada contam como inválidas.

### Modo tolerante e modo estrito

O primeiro teste no Colab mostrou que a regra acima, aplicada ao pé da letra, rejeitava notas lidas quase certas. Passamos a medir de dois jeitos:

- **Estrito:** a regra acima, sem exceção.
- **Tolerante** (usado na decisão): aceita a **vírgula decimal** (`2,000`), a **unidade em outra caixa** (`Kg`, `kg`, `Un`, como cada layout imprime) e, quando a **chave de acesso** não fecha em 44 dígitos, descarta só a chave e mantém a nota. A chave é opcional no esquema e é a parte mais difícil de ler, então um dígito errado não deve anular os itens. O erro da chave continua contado em `chave_correta`.

O número estrito é sempre exibido junto, para que a regra de decisão não pareça ajustada ao resultado. A mudança foi feita **depois** de ver o primeiro resultado, e isso está registrado aqui de propósito.

## Métricas do avaliador

[`treino/avaliacao.py`](../src/ocr/treino/avaliacao.py) recebe os textos gerados e os rótulos e devolve:

| Métrica | Definição |
|---|---|
| `json_valido` | Fração das notas com saída válida no modo tolerante |
| `json_estrito` | O mesmo no modo estrito |
| `itens_lidos` | Descrições de item acertadas **exatamente**, sobre o total esperado, sem importar a ordem. Nota inválida conta zero |
| `data_correta` | Fração das notas com a data certa |
| `chave_correta` | Fração das notas com a chave de acesso exata |

## Critério de decisão do teste rápido

Decidido em 30/11 (Ângelo): **seguir com o Donut** se, em 20 notas de validação (sementes diferentes das de treino), `json_valido >= 90%` e `itens_lidos >= 50%`. Só JSON válido não basta, porque o modelo pode aprender o formato sem ler o texto. Com 50 notas de treino é um mínimo, e o treino completo deve ficar bem acima disso.

## Como o treino funciona

Código em [`treino/donut.py`](../src/ocr/treino/donut.py), chamado pelo notebook [`notebooks/s1_11_teste_rapido_donut.ipynb`](../src/ocr/notebooks/s1_11_teste_rapido_donut.ipynb).

- **Ponto de partida (D4):** `naver-clova-ix/donut-base-finetuned-cord-v2`, já ajustado em cupons fiscais, com entrada em retrato de 1280 × 960 px. Fotos mais altas que a proporção do modelo são reduzidas e completadas com margem, sem esticar.
- **Resolução de entrada:** é um parâmetro (`treino/entrada.py`), com padrão 1280 × 960 (altura × largura; os dois múltiplos de 32, o passo do encoder). A rodada grava o tamanho no `run.json` e num arquivo `entrada.json` ao lado do adaptador. A inferência lê esse arquivo e prepara a imagem do mesmo jeito que no treino; pesos antigos, sem o arquivo, usam o padrão. Assim, trocar a resolução não exige mudar a API.
- **LoRA** (PEFT) nas projeções de atenção do decoder (`q_proj`, `k_proj`, `v_proj`, `out_proj`) e do encoder (`query`, `key`, `value`), posto 16. Cerca de 2% dos 203 milhões de parâmetros são treinados.
- **Tokens novos:** as 13 tags do formato entram no vocabulário. O vocabulário do Donut tem entrada e saída **amarradas** (mesmo peso). Com LoRA isso esconde um problema: só a entrada aprenderia os tokens novos, e a saída nunca aprenderia a escrevê-los. Por isso desamarramos as duas matrizes e treinamos as linhas novas de cada uma (`trainable_token_indices`).
- **Entrada do decoder:** `<s_nota>` seguido do alvo, e rótulos iguais ao alvo deslocado. A geração começa do mesmo `<s_nota>`, então treino e inferência coincidem.
- **Limite do decoder:** 768 posições. Em 1.000 notas geradas, a maior usa 607 tokens (mediana 144, 99% até 559), então nada é truncado.
- **Precisão e memória:** `fp16` com *gradient checkpointing* (não reentrante) na GPU. O laço é próprio, sem `Trainer`, para ficar curto e explicável.

## Como rodar no Colab

1. Abra o notebook no Colab e escolha GPU T4.
2. *Executar tudo*. O notebook clona o repositório (público), instala as dependências de [`requirements-treino.txt`](../src/ocr/requirements-treino.txt), gera 50 notas de treino e 20 de validação, treina, avalia e imprime a decisão e um resumo para colar no Docs.

## Verificação feita no Mac (CPU), antes do Colab

Para não gastar sessão de GPU com erro de código, rodamos a tubulação inteira em CPU: carregamento, tokens novos, LoRA, treino, geração e avaliador. Dois exemplos curtos, sobreajustados por 50 passos, viram texto lido da foto, com as tags novas, em formato válido, e a perda caiu de 13,7 para 0,08. Isso prova que o código funciona. **Não** prova o desempenho com 50 notas, nem o `fp16` e o consumo de memória na T4, que só o Colab mostra.

## Reavaliar sem retreinar

O notebook salva os textos gerados em `/content/textos.json` e, na última célula, os baixa. Para medir de novo com outra versão do avaliador, num processo limpo, e ver **por que cada nota inválida falhou**:

```bash
python -m treino.reavaliar --textos /content/textos.json --validacao /content/dados/validacao --detalhes 3
```

No computador, sem GPU: as notas de validação são determinísticas (mesma semente, mesmo rótulo), então basta regenerá-las e apontar para o arquivo baixado:

```bash
cd src/ocr
python -m gerador.lote --saida ../../data/ocr/validacao-s1-11 --quantidade 20 --semente-inicial 200000
python -m treino.reavaliar --textos ~/Downloads/textos.json --validacao ../../data/ocr/validacao-s1-11 --detalhes 3
```

`--detalhes N` mostra também o fim do texto gerado das primeiras N notas inválidas (útil para ver saída truncada). Serve também para a avaliação final (S2-05).

## Primeiro resultado no Colab (30/11)

Tesla T4, 50 notas de treino, 30 épocas, lote 2: **14,8 minutos** e **4,6 GB** de memória no pico (a T4 tem 16 GB, então há folga para lote e resolução maiores). A perda foi de 14,14 para 0,141.

Validação em 20 notas, medida **antes** de existir o modo tolerante: JSON válido 5%, itens lidos 1%, data 0%, chave 5%. Pelo critério, "trocar de modelo ou treinar mais".

Os exemplos mostram que o número subestima o modelo: ele escreve as tags certas e lê quase tudo (`HAMBURGUER BOV PERDIGAO ANGUS 672G` exato, `PAO FRANCES` 2.196, `QJO COALHO` 1.978). Os erros observados são letras trocadas (`COOLHO` por `QJO COALHO`, `AMRICANA`), um dígito na data (`2025-01-01` por `2025-01-10`) e a vírgula decimal (`2,000`) que o avaliador rejeitava. O resultado com o avaliador tolerante está em registro à parte.

## Mudança de configuração do teste (30/11)

O treino original (50 notas, 30 épocas) foi perdido quando a sessão do Colab reiniciou, antes de reavaliarmos com o avaliador tolerante. Como o treino teria de ser refeito de qualquer jeito, a segunda rodada usa **200 notas e 10 épocas**: o mesmo número de exemplos vistos, com quatro vezes mais variedade. O critério de decisão não muda. É um desvio consciente do "50 notas" da issue, registrado aqui; o que o teste precisa provar (aprende o formato, lê o texto e cabe na GPU gratuita) vale igual com mais dados.

## Segundo resultado no Colab (30/11): 200 notas, 10 épocas

T4, **18,9 minutos**, 4,6 GB de memória no pico, perda de 14,64 para 0,24. Validação em 20 notas, com o avaliador tolerante:

| Métrica | Resultado | Critério |
|---|---|---|
| JSON válido | 90% (estrito 45%) | 90% (atingido, no limite) |
| Itens lidos (descrição exata) | **38%** | 50% (**não atingido**) |
| Itens próximos (até 2 letras de diferença) | 63% | informativo |
| Data correta | 30% | informativo |
| Chave de acesso correta | 30% | informativo |

Pelo critério combinado em 30/11, **a decisão é "não atingiu"**. A análise dos textos gerados mostra o que há por trás:

- **Erros de letra, não de formato.** Descrições exatas: 41%; com até 1 letra de diferença: 55%; até 2: 64%. Exemplos: `AMRICANA` por `AMERICANA`, `900AL` por `900ML`, `FRALDIHA` por `FRALDINHA`. É leitura de texto minúsculo com pouco treino.
- **Duas notas inválidas valem 20% dos itens** e contam como zero. Uma delas tinha uma só tag quebrada (11 `<s_descricao>` abertas e 10 fechadas), e a outra uma data truncada. Nas 18 notas válidas, as descrições exatas ficam em torno de 52%.
- **Data:** nos layouts A e B o ano e o mês saem certos, e o dia quase sempre errado; no layout C, que imprime a data também em formato ISO, acerta. Um dia errado tem efeito pequeno na despensa.
- **Chave de acesso:** 30%. É a parte mais difícil de ler (44 dígitos em texto pequeno) e é opcional no esquema.
- O treino terminou longe da convergência (perda 0,24), então o resultado reflete **pouco treino**, e não necessariamente o limite do modelo.

Cada rodada e o que mudou entre elas está em [`ocr-experimentos.md`](ocr-experimentos.md).

## Terceiro resultado e decisão da S1-11 (01/12): 300 notas, 20 épocas

T4, **59,8 minutos**, 4,6 GB de memória no pico, perda de 13,03 para 0,208. A validação, medida a cada 5 épocas, subiu a cada medição:

| Época | JSON válido | Itens lidos | Itens próximos | Data |
|---|---|---|---|---|
| 5 | 70% | 28% | 51% | 35% |
| 10 | 100% | 49% | 75% | 45% |
| 15 | 100% | 56% | 81% | 95% |
| 20 | 95% | **61%** | 82% | 85% |

No fim, com o avaliador tolerante: JSON válido 95% (estrito 35%), itens lidos 61%, itens próximos 82%, data 85%, chave de acesso 25%.

**Decisão: seguir com o Donut.** O critério combinado (JSON válido de 90% ou mais e itens lidos de 50% ou mais) foi atingido, a GPU gratuita dá conta (T4, 4,6 GB de 16 GB) e a curva mostra que os erros eram de treino curto: 10 épocas na rodada anterior deram 38% de itens lidos.

O que isso **não** garante:
- A validação tem 20 notas, então há uns 8 a 10 pontos de incerteza nos 61%, e o limite de 50% fica dentro dessa margem.
- É validação sintética. O desempenho nas notas reais só aparece na S2-05.
- A chave de acesso (25%) e a data seguem como pontos fracos; a data melhorou muito com o treino, e a chave é opcional no esquema.
- A curva ainda sobe na época 20, com retorno decrescente. A S2-03 mede o efeito de mais notas (500, 1.000 e 2.000).

O histórico completo das três rodadas, com o que mudou em cada uma, está em [`ocr-experimentos.md`](ocr-experimentos.md).

## Curva de aprendizado no Kaggle (S2-03)

O notebook [`s2_03_curva_de_aprendizado_kaggle.ipynb`](../src/ocr/notebooks/s2_03_curva_de_aprendizado_kaggle.ipynb) treina no dataset v1 e mede sempre nas mesmas 250 notas de validação. Ele baixa o dataset pelo `python -m artefatos` (ver [`ocr-artefatos.md`](ocr-artefatos.md)) e chama `treino.rodada.executar_rodada`, que:

- usa as primeiras N notas da divisão `train` (as menores rodadas são subconjuntos das maiores);
- recusa rodar se alguma nota tiver tokens demais para o decoder (o rótulo seria cortado em silêncio);
- salva o adaptador, os textos gerados e um `run.json` com dataset (versão e hash), commit do código, configuração, tempos, memória, perda e métricas.

| Rodada | Notas | Épocas | Passos | Avaliação intermediária |
|---|---|---|---|---|
| R4 | 500 | 20 | 5.000 | época 10 |
| R5 | 1.000 | 10 | 5.000 | época 5 |
| R6 | 2.000 | 5 | 5.000 | nenhuma |

Os passos são os mesmos nas três rodadas, para a diferença vir da quantidade de dados e não de treinar mais. Cada rodada cabe numa sessão do Kaggle (cerca de 1h40 de treino na T4, mais cerca de 20 minutos por avaliação de 250 notas, estimativa a confirmar). O Kaggle roda em segundo plano com o navegador fechado (*Save & Run All*), e o token de leitura do Hugging Face fica em *Secrets*.

Verificação feita antes de ir ao Kaggle: uma rodada de uma época com um dataset de 4 notas, na CPU do Mac, passou de ponta a ponta (treino, avaliação, adaptador, `run.json`).

## Limitações

- A comparação de descrição é exata. Um erro de uma letra conta como item não lido, o que é severo. A versão tolerante (distância de edição) fica para a avaliação final (S2-05).
- As notas de validação são sintéticas. O resultado nelas **não** estima o desempenho nas notas reais, que só entram no teste final (S2-04 e S2-05).
