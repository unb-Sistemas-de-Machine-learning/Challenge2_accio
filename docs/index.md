# VIMA

![Documentação técnica da VIMA](assets/docs/vima-docs-capa.png)

A VIMA ajuda a aproveitar o que já há em casa. Você fotografa a nota do mercado, um
modelo de OCR treinado pelo grupo lê os itens, você confere e a despensa é atualizada.
Um chat com agentes sugere receitas com o que você tem.

[Experimentar a VIMA](https://vima-app.brazilsouth.cloudapp.azure.com){ .md-button .md-button--primary }
[Ver o código](https://github.com/unb-Sistemas-de-Machine-learning/Challenge2_accio){ .md-button }

O servidor fica ligado nos períodos de teste e se desliga às 02h.

!!! warning "Antes de usar"
    A VIMA apoia a sua decisão. Ela não é aconselhamento nutricional nem garantia de
    segurança alimentar, e os valores nutricionais podem ser estimados.

## Resultados medidos

| O que | Resultado | Detalhes |
|---|---|---|
| Leitura de notas sintéticas (250 notas de teste) | 81% dos itens exatos (72% na validação) | [Avaliação do OCR](ocr-avaliacao.md) |
| Leitura de notas reais, digitadas do zero (5 notas) | 15% dos itens exatos, 51% a até 2 letras | [Avaliação do OCR](ocr-avaliacao.md) |
| Busca de receitas, Recall@5 (30 consultas) | vetorial 0,618; híbrida 0,717; com re-rank 0,718 | [Avaliação da busca](avaliacao-busca.md) |
| Roteamento dos agentes (41 conversas sem foto) | 41 de 41 | [Avaliação dos agentes](avaliacao-agentes.md) |
| Efeito na despensa em conversas novas | certo em 12 de 15 | [Avaliação dos agentes](avaliacao-agentes.md) |
| Custo e tempo por conversa | US$ 0,001; 4 s na despensa, 16 s em receitas | [Avaliação dos agentes](avaliacao-agentes.md) |

A leitura de notas reais é o ponto mais fraco do projeto. Por isso nada de uma nota
entra na despensa sem a pessoa conferir item por item.

## Ainda não implementado

Situação em 08/12/2026:

- DAGs `geracao_notas_sinteticas` e `qualidade_ocr`. Estão prontas no Airflow a
  `ingestao_receitas` e a `enriquecimento_receitas`.
- Confirmação antes de o chat alterar a despensa: hoje, quando você pede para adicionar,
  mudar ou remover um item, o agente grava direto.
- Publicação automática: a produção é atualizada à mão, por SSH.

## Por onde começar

| Se você quer | Leia |
|---|---|
| Entender o todo e as decisões | [Arquitetura](arquitetura.md) |
| Saber como a nota é lida | [Da foto à despensa](leitura-de-notas.md) |
| Rodar no seu computador | [Como rodar](como-rodar.md) |
| Ver como está no ar | [Produção na Azure](deploy.md) |

Projeto da disciplina Tópicos Especiais em Engenharia de Software (UnB, Lab Livre),
Challenge 2, tema qualidade de vida.
