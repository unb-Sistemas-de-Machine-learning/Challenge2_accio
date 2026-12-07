# Avaliação dos agentes: acerto, custo e latência (S3-12)

Medição de 07/12 com o LLM real (`deepseek-flash`), no mesmo fluxo do `POST /chat`: supervisor, especialistas e montagem das receitas citadas.

## Resumo

- O **roteamento acertou 41 de 41** conversas sem foto. Nenhuma das 135 chamadas de ferramenta devolveu erro.
- Nas **15 conversas novas**, o efeito na despensa saiu certo em **12**. Numa delas o agente **afirmou ter somado um item sem ter chamado a ferramenta**.
- **21 de 175** ingredientes mostrados como "você tem" eram outro produto (ex.: leite de amêndoas, quando havia leite). Isso afeta 16 de 52 receitas.
- Uma conversa custa em média **US$ 0,001** (US$ 0,002 no horário de pico).
- A resposta leva **4 s** para a despensa e **16 s** para receitas.

## Como medimos

| Item | Valor |
|---|---|
| Conjunto S1-09 | 31 conversas (versão 3). **Já usado para ajustar os prompts**: serve de regressão, não de generalização |
| Conversas novas | 15, escritas depois de os prompts estarem fechados e gravadas no Git antes da execução (commit `14a9363`) |
| Prompts | supervisor-v3, inventario-v6, receitas-v5, receitas-citadas-v1 |
| Fotos | Duas notas sintéticas (mercado e farmácia), lidas pelo OCR R7 do grupo |
| Banco | Esquema próprio, com a mesma despensa de 12 itens reposta antes de cada conversa |
| Máquina | Mac M4 do Ângelo; o LLM é remoto |

Para cada conversa o avaliador confere: a rota, as ferramentas esperadas, se a **despensa ficou como deveria** (inclusive quando não devia mudar), os tokens e o tempo de cada agente. Depois, todas as respostas e os ingredientes marcados como "tenho" foram revisados. **Essa revisão foi feita pela IA que ajuda o projeto, sem revisão humana.**

Os traços ficam no LangFuse com a tag `avaliacao`. As tabelas saem dos tokens informados pela API do LLM, com o preço do `deepseek-flash` em 07/12 (US$ por milhão de tokens, fora do pico: entrada 0,15, entrada em cache 0,003, saída 0,60; no pico, o dobro).

## Acerto

| Conjunto | Conversas | Rota certa (sem foto) | Ferramentas esperadas | Despensa certa | Ferramentas com erro | Falhas |
|---|---|---|---|---|---|---|
| S1-09 | 31 | 26/26 | 31/31 | 31/31 | 0/90 | 0 |
| Novas | 15 | 15/15 | 12/15 | 12/15 | 0/45 | 0 |

As 5 conversas com foto vão ao Inventário por regra, sem LLM, e por isso ficam fora da conta de roteamento.

## Custo e latência por conversa

| Categoria | n | Tempo médio (s) | Pior (s) | Chamadas ao LLM | Tokens de entrada | Tokens de saída | US$ fora do pico | US$ no pico |
|---|---|---|---|---|---|---|---|---|
| Despensa | 13 | 3,9 | 5,0 | 3,4 | 5.013 | 126 | 0,00021 | 0,00042 |
| Nota (foto) | 5 | 4,4 | 4,8 | 2,0 | 3.059 | 70 | 0,00011 | 0,00022 |
| Receita | 12 | 16,0 | 22,1 | 6,2 | 18.214 | 2.723 | 0,00226 | 0,00451 |
| Mista | 7 | 16,9 | 22,5 | 8,4 | 22.541 | 2.496 | 0,00216 | 0,00432 |
| Fora do escopo | 7 | 1,4 | 1,5 | 1,0 | 927 | 93 | 0,00008 | 0,00016 |
| Preferência | 2 | 1,4 | 1,7 | 1,0 | 926 | 93 | 0,00008 | 0,00016 |
| **Todas** | 46 | 8,6 | 22,5 | 4,3 | 10.112 | 1.152 | 0,00100 | 0,00201 |

Mediana de 4,6 s e 90% das conversas em até 20 s. As 46 conversas somaram 197 chamadas e US$ 0,05 (US$ 0,09 no pico). **81% dos tokens de entrada vieram do cache** do provedor, porque as conversas rodaram em sequência; sem cache, o total no pico seria US$ 0,20, ou cerca de US$ 0,004 por conversa.

## Por agente

| Agente | Vezes que atuou | Tempo médio (s) | Chamadas ao LLM | US$ por vez (fora do pico) |
|---|---|---|---|---|
| Supervisor | 46 | 1,1 | 0,9 | 0,00005 |
| Inventário | 24 | 3,1 | 2,4 | 0,00016 |
| Receitas | 18 | 7,9 | 4,5 | 0,00093 |
| Montagem das receitas | 18 | 7,0 | 1,0 | 0,00130 |

A **montagem** (traduzir as receitas para o app) é uma chamada só, mas é a mais cara e responde por quase metade do tempo de um pedido de receita. Traduzir o acervo uma vez, em lote, e guardar no banco cortaria esse custo.

## Verificação contra a despensa

Dos 175 ingredientes marcados como "tenho" em 52 receitas, **154 estavam certos (88%)** e **21 eram outro produto**:

| Havia na despensa | Foi marcado como "tenho" |
|---|---|
| leite | leite de amêndoas, leite vegetal |
| cebola | cebolinha, cebola frita |
| tomate | extrato e molho de tomate |
| feijão | vagem |
| batata | batata-doce |
| arroz, macarrão | arroz temperado pronto, macarrão de arroz, macarrão instantâneo temperado |

A causa é o cruzamento por texto: "milk" está contido em "almond milk". É o caso mais sensível num pedido vegano ou com restrição alimentar.

## Falhas nas respostas

| Conversa | O que aconteceu |
|---|---|
| "trouxe 2 kg de batata, o que preparo?" | O Inventário disse que somou e que ficaram 4 kg, **sem chamar a ferramenta**; a despensa continuou com 2 kg |
| "acabou o macarrão, me indica outra coisa" | Não removeu o item e contestou o usuário |
| "joguei fora o iogurte" (havia 2) | Registrou 1 e só depois perguntou; o pedido é ambíguo |
| Pedidos mistos | Em 4 dos 5 turnos com os dois especialistas, o Inventário falou fora do papel: em 2 sugeriu pratos que não vêm do acervo, em 2 disse que receitas não eram com ele |
| Nota de farmácia | 4 dos 5 itens recusados; "paracetamol", lido com erro pelo OCR, passou. A nota foi sinalizada como não sendo de mercado |
| "alguma receita vegana?" | Não pediu para o usuário conferir os ingredientes |

Os prompts já proíbem afirmar uma alteração não confirmada e comentar a parte de receitas. O modelo descumpriu a instrução: **regra importante precisa de garantia em código, não só no prompt**.

## Correções e nova execução

Dois defeitos tinham solução em código e foram corrigidos no mesmo dia:

- **Pedido misto:** o texto do Inventário passou a ser montado a partir do que as ferramentas devolveram ("Atualizei leite: agora 3 L"). Se nada mudou, ele diz isso. O texto livre do modelo é descartado nesses turnos.
- **Cruzamento:** um ingrediente só conta se for o mesmo produto. Palavras como *almond*, *paste*, *sauce*, *sides* e expressões como *spring onion* e *sweet potato* separam o derivado do alimento (a montagem das receitas ganhou a mesma instrução, `receitas-citadas-v2`).

As 11 conversas com falha foram repetidas:

| Medida, nas 11 conversas | Antes | Depois |
|---|---|---|
| Turnos mistos com o Inventário fora do papel | 4 de 5 | 0 de 5 |
| Alteração afirmada sem ter sido feita | 1 | 0 |
| Ingredientes "tenho" errados | 21 de 120 | 1 de 90 |
| Despensa certa nas duas conversas que falharam | 0 de 2 | 0 de 2 |
| Tempo médio e custo | 18,2 s, US$ 0,0025 | 17,6 s, US$ 0,0024 |

**O que a correção não resolve:**
- Em "trouxe 2 kg de batata" e "acabou o macarrão", dentro de um pedido de receita, o Inventário **continua não alterando a despensa**. A resposta agora é honesta e pede uma mensagem separada, mas a tarefa não é feita.
- Em uma resposta, o texto do agente de Receitas disse "você já tem tudo" contrariando o cruzamento (faltavam cenoura e cebolinha). O cartão da receita estava certo.
- O erro restante ("tomate seco") entrou na lista depois desta execução.

Estes números mostram que a correção funcionou **nos casos que a motivaram**, não que vale para qualquer pedido. As receitas sugeridas mudam entre execuções, e não conferimos o contrário (alimento que há em casa mostrado como falta).

## Limitações da avaliação

- Poucas conversas (46) e uma única execução: o modelo não é determinístico, e outra rodada pode dar números um pouco diferentes.
- As conversas novas foram escritas pela IA que ajuda o projeto, não por usuários.
- Revisão das respostas e dos ingredientes sem segunda pessoa.
- Só conversas de um turno: a memória entre turnos não foi medida.
- Fotos sintéticas. O acerto do OCR em notas reais está em [`ocr-experimentos.md`](ocr-experimentos.md).
- Latência medida no Mac; no servidor, só CPU, o OCR será mais lento.
- O gabarito do conjunto antigo mudou na versão 3: as conversas com nota passaram a esperar só `ler_nota`, e `d01` passou a esperar atualização em vez de inclusão.

## Como repetir

Com o Postgres no ar, as receitas carregadas, os pesos do OCR e o `.env` preenchido, a partir de `src/agents`, com `DATABASE_URL` no ambiente:

```bash
OCR_REVISAO=r7 OCR_PASTA_DOS_PESOS=../../weights/ocr/r7 PYTHONPATH=.:../api:../rag:../ocr python -m agentes.avaliar
```

Resultados em [`resultados_agentes.json`](../src/agents/avaliacao/resultados_agentes.json), nova execução em [`resultados_pos_correcao.json`](../src/agents/avaliacao/resultados_pos_correcao.json) e revisão em [`revisao_manual.json`](../src/agents/avaliacao/revisao_manual.json). O avaliador fica fora do CI porque usa o LLM pago; o CI testa as funções de medição.
