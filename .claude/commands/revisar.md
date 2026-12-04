---
description: Revisão técnica do que mudou (ou de um PR), com correções propostas
argument-hint: [arquivo, branch ou número do PR, opcional]
---
Alvo: $ARGUMENTS (se vazio: `git diff main...HEAD` e `git status`; se for número, `gh pr diff <n>` e `gh pr view <n>`).

1. Carregue a skill da frente do código e a `devops`.
2. Revise por severidade:
   - **Bloqueia o merge**: bug, segredo ou nota real no diff, SQL montado com string, falta de idempotência, erro engolido, contrato quebrado sem aviso, teste faltando para lógica nova, CI que não roda o que deveria.
   - **Importante**: design, acoplamento entre frentes, custo (LLM, Azure), desempenho, clareza.
   - **Detalhe**: nomes, comentários, estilo que o ruff não pega.
3. Para cada ponto: arquivo e linha, por que importa, e a correção proposta (trecho curto). Se o Ângelo disser "corrige", aplique.
4. Confira os critérios de aceite da issue ligada ao branch e diga o que falta.
5. Se o código for de outro colega (PR dele), escreva também o comentário de revisão pronto para o Ângelo colar no GitHub, em tom respeitoso e direto. Não poste nada.
