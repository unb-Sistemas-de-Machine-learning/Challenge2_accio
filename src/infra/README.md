# infra

Infraestrutura, contêineres e entrega.

## O que há aqui
- `Dockerfile`: imagem de produção com API, agentes, busca e OCR (PyTorch só CPU).
- `requirements.txt`: dependências dessa imagem.
- `db/init/`: extensões criadas na primeira subida do banco.
- `azure/cloud-init.yaml`: instala o Docker na VM quando ela é criada.
- `web.Dockerfile` e `Caddyfile`: geram o site a partir de `src/app` e o servem com HTTPS.

Fora desta pasta: `compose.yaml` (ambiente local), `compose.prod.yaml` (produção) e
`.github/workflows` (integração contínua).

## Documentação
- [Ambiente local com Docker](../../docs/ambiente-docker.md)
- [Produção na Azure](../../docs/deploy.md): como ligar, desligar, publicar e recriar.

## Decisões
- **Docker para todos.**
- **Produção na Azure** (créditos de estudante): uma VM com Docker Compose, ligada só
  para testes e apresentação.
- **CI** no GitHub Actions; publicação manual por SSH.
- **LangFuse Cloud** (plano gratuito) para rastreabilidade.
- Dataset e pesos do OCR ficam fora do Git.

## Segredos
Só no `.env` (local e na VM) e em **GitHub Secrets**. Nunca no Git.

## Frente
DevOps, integração e arquitetura (Ângelo).
