# Avaliação da busca de receitas (S2-13)

## O que foi medido

Três formas de buscar no acervo de 6.405 receitas, sobre as mesmas
[30 consultas julgadas](avaliacao-conjuntos.md):

- **Vetorial:** só a proximidade de significado (embeddings MiniLM no pgvector).
- **Híbrida:** vetorial, por palavra (`tsvector`) e por título parecido (`pg_trgm`),
  fundidas por Reciprocal Rank Fusion.
- **Híbrida + re-rank:** os 20 primeiros da híbrida reordenados pelo cross-encoder
  `ms-marco-MiniLM-L-6-v2`, que lê a consulta e a receita juntas.

Métricas: **Recall@k** é a fração de relevantes no topo, dividida por
`min(k, relevantes)` (pergunta se o topo está cheio de relevantes). **MRR@10** é o
inverso da posição da primeira relevante: 1,0 quando ela vem em primeiro.

## Resultado (07/12/2026, Mac M4, CPU)

| Configuração | Recall@5 | Recall@10 | MRR@10 | Tempo por busca |
|---|---|---|---|---|
| Vetorial | 0,618 | 0,615 | 0,781 | 8 ms |
| Híbrida | 0,717 | 0,704 | 0,873 | 11 ms |
| Híbrida + re-rank | 0,718 | 0,715 | 0,841 | 90 ms |

Para reproduzir, com o `DATABASE_URL` do banco carregado, em `src/rag`:

```bash
python -m receitas.avaliacao_busca
```

O comando grava [`resultados_busca.json`](../src/rag/avaliacao/resultados_busca.json),
com os valores de cada consulta.

## Conclusões

**Híbrida sobre vetorial: ganho de cerca de 10 pontos, sem custo de tempo.** Melhorou
13 consultas, piorou 9 e empatou 8. O intervalo de 95% da diferença de Recall@5 vai
de −3 a +24 pontos (*bootstrap* sobre as 30 consultas): é uma tendência forte, não uma
prova. O ganho se concentra onde a palavra exata importa:

| Tema da consulta (n) | Vetorial | Híbrida | Com re-rank |
|---|---|---|---|
| ingrediente (8) | 0,80 | 0,85 | 0,93 |
| culinária (5) | 0,66 | 0,70 | 0,78 |
| tipo de prato (5) | 0,88 | 0,88 | 0,80 |
| restrição alimentar (4) | 0,30 | 0,45 | 0,50 |
| intenção, como "algo para um dia frio" (3) | 0,67 | 0,27 | 0,20 |
| erro de digitação (2) | 0,12 | 1,00 | 0,62 |
| o que há na despensa (3) | 0,33 | 0,73 | 0,80 |

(Recall@5; grupos pequenos servem para orientar, não para concluir.)

**Re-rank sobre híbrida: empate.** Recall@5 +0,002 (intervalo de −9 a +9 pontos) e
MRR@10 −0,03, com oito vezes o tempo. Uma explicação provável é que o cross-encoder
foi treinado em perguntas e trechos da web (MS MARCO), não em receitas.

**Decisão: o re-rank fica ligado no agente de Receitas.** O motivo não é ganho medido,
porque não houve. Ele não piora o que o agente usa (as 5 receitas, que o modelo lê
todas), os 80 ms a mais somem perto dos segundos do LLM e é a arquitetura prevista.
Se a memória apertar no servidor, é o primeiro componente a desligar.

**Traduzir a consulta para o inglês é indispensável.** Com o pedido em português, o
Recall@5 cai para 0,04. O número exagera um pouco a queda, porque cerca de 90% das
receitas trazidas nesse caso não foram julgadas, mas a diferença é grande demais para
vir só disso. Por isso o agente de Receitas reescreve o pedido em inglês.

## Limitações

- **Julgamento feito por IA, sem revisão humana.** A
  [folha de revisão](../src/rag/avaliacao/folha_de_revisao.md) permite conferir.
- **Conjunto pequeno (30 consultas),** insuficiente para separar diferenças menores
  que uns 10 pontos.
- **Viés de agrupamento.** Na primeira rodada, o re-rank trouxe receitas que ninguém
  havia julgado (14 no top 10) e elas contavam como erro. Julgamos 15 receitas
  pendentes (5 relevantes) e medimos de novo; essa segunda leva foi julgada já vistos
  os resultados parciais.
- **Sem filtros.** A avaliação mede a ordenação; filtros de tempo ou calorias não
  entram.
- **Não comparado:** `bge-reranker-base`, um re-rank maior, fica como trabalho futuro.
