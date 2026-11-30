---
description: Sincroniza o pipeline com o repositório e mostra o painel do projeto
---
1. Somente leitura: `git fetch --prune`, `gh issue list --state all --limit 100`, `gh pr list --state all --limit 20`, `gh run list --limit 10`.
2. Atualize `.claude/estado/pipeline.md`: status de cada issue com evidência (PR e data), tabela da esteira, seção "Agora", "Última sincronização" e uma linha no "Histórico" se algo mudou.
3. Mostre um painel curto:
   - **Feito / total** por etapa (0 a 5).
   - **Atrasos**: itens do caminho crítico depois da data-alvo (em dias).
   - **Bloqueios**: o que está parado e quem destrava.
   - **Esteira**: versão atual da CI/CD e se a `main` está verde.
   - **Decisões pendentes** que vencem nos próximos dois dias.
   - **Próxima etapa recomendada** em uma linha.
4. Se o caminho crítico atrasou mais de um dia, sugira `/replanejar`.
