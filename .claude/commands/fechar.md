---
description: Fecha a etapa atual: verifica, prepara commit e PR, atualiza pipeline e diário DevOps
---
1. **Verificação**: rode lint e testes da área (`ruff check .`, `ruff format --check .`, `pytest`, `npx tsc --noEmit` no app, `docker compose config -q` se mexeu no Compose). Se falhar, corrija antes de seguir.
2. **Critérios de aceite**: confira um a um contra a issue (`gh issue view <n>`). Diga quais estão atendidos e quais não. Se algum não está, a etapa não fecha: diga o que falta.
3. **Higiene**: nada de segredo, `.env`, nota real, dataset ou peso no `git status`/`git diff`; `.env.example` e READMEs atualizados se a etapa mudou o ambiente.
4. **Revisão independente**: para mudanças grandes (mais de ~200 linhas ou que mexem em infra, contrato ou banco), chame o subagente `revisor` e traga os pontos dele.
4b. **Documentação**: confira em `docs/` se tudo que esta etapa introduziu (decisões, comandos, variáveis, limitações) está documentado e liste o que falta; escreva o que faltar. Prepare também o trecho para colar no Docs do grupo.
5. **Commit e PR** (só com o "ok" do Ângelo): proponha a mensagem de commit em Conventional Commits (`tipo(recurso): Descrição. Issue associada: S1-02.`, sem co-author) e a descrição do PR no template do repo (`.github/pull_request_template.md`), para a `develop` (ou `develop` → `main`), citando `#<n>`, "Como testar" e checklist preenchido. Mostre o comando `gh pr create` que você vai rodar e espere o ok.
6. **Pipeline**: marque a etapa como `[andamento]` com o PR (vira `[feito]` quando o PR entrar), atualize "Agora", a tabela da esteira se ela mudou e o "Histórico".
7. **Diário DevOps**: adicione a entrada no formato de `.claude/estado/diario-devops.md` (fases, o que fizemos, por quê, como o mercado faz, para estudar, arquivos, PR).
8. **Docs**: liste em até 3 linhas o que deve ir para o documento técnico (decisão, métrica, limitação). Não edite o Docs sem ele pedir.
9. Termine dizendo a próxima etapa recomendada em uma linha.
