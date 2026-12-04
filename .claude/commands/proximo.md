---
description: Diz exatamente o que fazer agora, pergunta o que falta decidir e começa a etapa
argument-hint: [código da issue, opcional, ex. S1-10]
---
Objetivo: sair deste comando trabalhando na etapa certa, sem dúvida pendente. Issue pedida: $ARGUMENTS (se vazio, você escolhe).

1. **Sincronize** (somente leitura): `git fetch --prune`, `git status`, branch atual, `gh issue list --state all --limit 100`, `gh pr list --state all --limit 15`, `gh run list --limit 5`. Compare com `.claude/estado/pipeline.md` e corrija o arquivo se divergir (issue fechada = `[feito]` com o PR; PR aberto = `[andamento]`).
2. **Alerta primeiro**: CI vermelho na `main`, PR parado esperando revisão ou alterações locais não salvas vêm antes de qualquer etapa nova. Diga o que é e proponha resolver.
3. **Escolha a etapa** (se não veio em $ARGUMENTS): a primeira do caminho crítico que está desbloqueada e é do Ângelo; em empate, a que destrava mais colegas. Diga em até 3 linhas: qual, por quê agora, e o que ela destrava.
4. **Leia a issue**: `gh issue view <n>`. Liste os critérios de aceite e confira "Depende de". Se algo bloqueia, proponha o desbloqueio (mock, contrato, ordem diferente) ou outra etapa.
5. **Carregue a skill da frente** e a `devops`.
6. **Pergunte** (ferramenta de múltipla escolha, até 4 perguntas, opção recomendada primeiro com o motivo): só decisões que mudam a implementação, incluindo as da tabela "Decisões pendentes" do pipeline que pertencem a esta etapa e riscos que ele pode não ter visto. Se não houver dúvida real, pule.
7. **Plano curto**: branch da frente (`chore/geral` ou `feature/...`), etapas numeradas, cada uma com o porquê em 2 a 4 linhas (cada um verificável), arquivos que vão mudar, testes, o que muda na esteira (CI/CD) e o critério de pronto (os critérios de aceite da issue).
8. **Comece**: use (ou crie, a partir da `develop` atualizada) a branch da frente, marque a etapa como `[andamento]` no pipeline (com a branch) e atualize a seção "Agora". Execute **só a etapa 1**, rode lint/testes, mostre e espere o ok antes da etapa 2.
9. Colegas só dão suporte: não escreva mensagens para eles; destrave com mock ou contrato.
