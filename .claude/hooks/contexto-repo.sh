#!/usr/bin/env bash
# Hook SessionStart: o que este script imprime entra no contexto do Claude
# no início de cada sessão. Só lê; nunca altera o repositório.
# Compatível com o bash 3.2 do macOS. Não falha a sessão se algo der errado.

cd "${CLAUDE_PROJECT_DIR:-.}" 2>/dev/null || exit 0

echo "## Contexto automático do repositório ($(date '+%d/%m/%Y %H:%M'))"
echo
echo "Branch atual: $(git branch --show-current 2>/dev/null || echo '?')"

echo
echo "### Alterações locais (git status)"
mudancas="$(git status --short 2>/dev/null | head -30)"
if [ -n "$mudancas" ]; then echo "$mudancas"; else echo "(nenhuma)"; fi

echo
echo "### Últimos commits da main"
git log origin/main --oneline -8 2>/dev/null || git log --oneline -8 2>/dev/null

echo
echo "### Branches locais"
git branch --format='%(refname:short)' 2>/dev/null | head -20

if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
  echo
  echo "### Pull requests (últimos 10)"
  gh pr list --state all --limit 10 2>/dev/null || echo "(falha ao listar PRs)"
  echo
  echo "### Issues abertas"
  gh issue list --state open --limit 60 2>/dev/null || echo "(falha ao listar issues)"
  echo
  echo "### Issues fechadas"
  gh issue list --state closed --limit 40 2>/dev/null
  echo
  echo "### Últimas execuções do GitHub Actions"
  gh run list --limit 5 2>/dev/null || echo "(sem workflows ainda)"
else
  echo
  echo "(gh não está instalado ou autenticado: sem issues, PRs e CI neste contexto. Peça ao Ângelo para rodar 'gh auth login'.)"
fi

echo
echo "### Seção 'Agora' do pipeline"
if [ -f .claude/estado/pipeline.md ]; then
  awk '/^## Agora/{p=1; next} /^## /{if(p) exit} p' .claude/estado/pipeline.md
else
  echo "(pipeline.md não encontrado)"
fi

exit 0
