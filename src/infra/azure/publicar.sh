#!/usr/bin/env bash
# Roda dentro da VM, como azureuser, chamado pelo workflow de deploy por SSH.
set -euo pipefail

commit="$1"
cd ~/despensa

git fetch --quiet origin
git checkout --quiet --force --detach "$commit"

API_HOST_PORT=8000 docker compose -f compose.prod.yaml up -d --build --wait
curl -fsS http://localhost:8000/health
docker image prune -f > /dev/null

echo "Publicado: $commit"
