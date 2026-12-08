<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/vima-readme-escuro.png">
    <img alt="VIMA: mais vida no seu dia. Despensa e receitas a partir da nota do mercado." src="docs/assets/readme/vima-readme-claro.png" width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://vima-app.brazilsouth.cloudapp.azure.com"><strong>Experimentar</strong></a> ·
  <a href="https://unb-sistemas-de-machine-learning.github.io/Challenge2_accio/"><strong>Documentação</strong></a> ·
  <a href="https://unb-sistemas-de-machine-learning.github.io/Challenge2_accio/arquitetura/"><strong>Arquitetura</strong></a>
</p>

A VIMA ajuda a aproveitar o que já há em casa. Você fotografa a nota do mercado, um modelo
de OCR **treinado pelo grupo** lê os itens, você confere e a despensa é atualizada. Um chat
com agentes sugere receitas com o que você tem, no perfil **prático** (tempo e
ingredientes) ou **nutrição** (calorias, gordura e açúcar).

O servidor fica ligado nos períodos de teste e se desliga às 02h.

## Como funciona

<img alt="Fotografe a nota, confira os itens e cozinhe com o que você já tem." src="docs/assets/readme/vima-como-funciona.png" width="100%">

## Por dentro

| Camada | Tecnologia |
|---|---|
| App | React Native com Expo, no celular e na web |
| API | FastAPI |
| Leitura de notas | Donut com ajuste fino (LoRA) |
| Assistente | LangGraph: supervisor e agentes de Inventário e Receitas |
| Dados | PostgreSQL com pgvector, busca híbrida e re-rank; Apache Airflow |
| Entrega | Docker, GitHub Actions, Azure |

Decisões, métricas, riscos e como rodar estão na
[documentação](https://unb-sistemas-de-machine-learning.github.io/Challenge2_accio/).

## Equipe

<table align="center">
  <tr>
    <td align="center" width="20%"><a href="https://github.com/angeloldev"><img src="https://github.com/angeloldev.png" width="88" alt=""><br><strong>Ângelo</strong></a><br><sub>DevOps, arquitetura, OCR e agentes</sub></td>
    <td align="center" width="20%"><a href="https://github.com/matheus-06"><img src="https://github.com/matheus-06.png" width="88" alt=""><br><strong>Matheus</strong></a><br><sub>OCR</sub></td>
    <td align="center" width="20%"><a href="https://github.com/pedrossantoss"><img src="https://github.com/pedrossantoss.png" width="88" alt=""><br><strong>Pedro</strong></a><br><sub>Multiagente</sub></td>
    <td align="center" width="20%"><a href="https://github.com/yanrdgs-dev"><img src="https://github.com/yanrdgs-dev.png" width="88" alt=""><br><strong>Yan</strong></a><br><sub>Engenharia de dados</sub></td>
    <td align="center" width="20%"><a href="https://github.com/Rodrigoatila09"><img src="https://github.com/Rodrigoatila09.png" width="88" alt=""><br><strong>Rodrigo</strong></a><br><sub>App e API</sub></td>
  </tr>
</table>

> A VIMA apoia a sua decisão. Ela não é aconselhamento nutricional nem garantia de
> segurança alimentar.

<img alt="Projeto acadêmico da Universidade de Brasília, desenvolvido no Lab Livre." src="docs/assets/readme/vima-creditos.png" width="100%">
