# Produção na Azure

O site, a API, os agentes, a busca de receitas, o modelo de OCR e o PostgreSQL rodam
numa única máquina virtual (VM) na Azure, com Docker Compose. Qualquer pessoa usa o
VIMA pelo navegador, no celular ou no computador. O Airflow não vai para a nuvem: roda
no computador local, e a produção recebe uma cópia das receitas já processadas.

```
navegador ──HTTPS :443──► VM vima-api (São Paulo)
                           ├── web  (Caddy: site e certificado; /api repassa à API)
                           ├── api  (FastAPI + agentes + busca + OCR)
                           └── db   (PostgreSQL com pgvector)
```

## Por que assim

| Decisão | Motivo |
|---|---|
| Azure, e não AWS | O grupo tem créditos de estudante na Azure. |
| Uma VM com Compose | Mesmo formato do ambiente local; sem serviços cobrados à parte. |
| `Standard_D4as_v4` (4 vCPU, 16 GB) | O OCR roda em CPU e leva cerca de 30 s com 2 vCPU. A família `D4as_v5`, escolhida antes, tinha cota zero na assinatura. |
| São Paulo (`brazilsouth`) | Menor atraso na demonstração. Custa US$ 0,306 por hora ligada. |
| Imagem construída na própria VM | A imagem com PyTorch tem 2,4 GB; um registro de imagens não compensa para uma máquina só. |
| Banco dentro do Compose | Um banco gerenciado cobraria por hora mesmo sem uso. |
| Versão web do app | Testar por um link, sem instalar. Instalar no iPhone de terceiros exigiria a conta paga da Apple. |
| Caddy na frente | Obtém e renova o certificado HTTPS sozinho. Site e API no mesmo endereço, sem liberar acesso entre origens. |

## Ligar e desligar

A VM se desliga sozinha às 02h e é religada à mão quando alguém vai testar. Isso evita
gastar o crédito de estudante com a máquina ociosa.

Ligar automaticamente no primeiro acesso foi avaliado e ficou de fora. Uma VM desligada
não recebe pedidos, então seria preciso outro serviço sempre ativo para receber a
visita, ligar a máquina e pedir para aguardar, com outro endereço e mais uma permissão
na conta.

## Serviços

O arquivo [`compose.prod.yaml`](../compose.prod.yaml) define quatro serviços:

- `db`: PostgreSQL com as extensões `vector` e `pg_trgm`, sem porta exposta para fora.
- `preparar`: roda uma vez a cada subida. Aplica as migrações, o esquema das receitas e
  baixa os modelos de busca.
- `api`: inicia só depois que `preparar` termina com sucesso. Baixa os pesos do OCR do
  Hugging Face na versão de `OCR_REVISAO`. A porta 8000 só responde dentro da VM.
- `web`: gera o site a partir de `src/app` e o serve com o Caddy, no endereço da
  variável `DOMINIO`.

## Medições (08/12/2026)

| O que | Resultado |
|---|---|
| Construção da imagem na VM | 3 min |
| Cadastro e login | 0,2 s |
| Chat com sugestão de 3 receitas | 16 a 21 s |
| Leitura de uma nota sintética | 19 s |
| Construção do site na VM | 1 min |
| Memória em uso pela API | 1,3 GB de 16 GB |
| Religar a VM desalocada até o `/health` responder | 64 s |

São medições de uma chamada cada, para conferir que a produção funciona. As métricas de
qualidade estão nos documentos de avaliação.

## Uso no dia a dia

Os comandos `az` exigem `az login` na conta da assinatura.

```bash
az vm start      -g vima-prod -n vima-api   # liga; a API volta sozinha em cerca de 1 min
az vm deallocate -g vima-prod -n vima-api   # desliga e para de cobrar a máquina
az vm show -d -g vima-prod -n vima-api --query "{estado:powerState, ip:publicIps}"
curl https://<endereço>/api/health
```

- A VM é desalocada automaticamente todo dia às 02h (horário de Brasília). Para
  deixá-la no ar num período de testes:
  `az vm auto-shutdown -g vima-prod -n vima-api --off`.
- Desligar por dentro do sistema (`shutdown`) **não** para a cobrança; é preciso
  desalocar.
- Disco e IP fixo continuam cobrando com a VM desalocada.

O site fica em `https://<endereço>`, no formato
`<nome>.brazilsouth.cloudapp.azure.com`. O app no Expo Go aponta para a mesma API:

```bash
cd src/app && EXPO_PUBLIC_API_URL=https://<endereço>/api npx expo start -c
```

## Acesso pela rede

| Porta | Quem acessa |
|---|---|
| 80 e 443 (site) | qualquer pessoa; a 80 só redireciona para HTTPS |
| 22 (SSH) | apenas o IP de quem administra |
| 8000 (API) e 5432 (banco) | ninguém de fora |

Ao mudar de rede, o SSH precisa ser liberado de novo:

```bash
az network nsg rule update -g vima-prod --nsg-name vima-nsg -n ssh-meu-ip \
  --source-address-prefixes $(curl -s https://api.ipify.org)/32
```

## Publicar uma versão nova

```bash
ssh -i ~/.ssh/vima_azure azureuser@<IP-da-VM>
cd despensa
git fetch --tags && git checkout <tag ou branch>
API_HOST_PORT=8000 docker compose -f compose.prod.yaml up -d --build --wait
curl http://localhost:8000/health
docker compose -f compose.prod.yaml logs --tail 50 api   # se algo falhar
```

## Criar a produção do zero

1. Máquina, regras de rede e desligamento automático:

```bash
ssh-keygen -t rsa -b 4096 -f ~/.ssh/vima_azure
az group create -n vima-prod -l brazilsouth
az vm create -g vima-prod -n vima-api --image Ubuntu2404 --size Standard_D4as_v4 \
  --admin-username azureuser --ssh-key-values ~/.ssh/vima_azure.pub \
  --os-disk-size-gb 64 --storage-sku StandardSSD_LRS \
  --public-ip-sku Standard --public-ip-address-allocation static \
  --nsg vima-nsg --nsg-rule NONE --custom-data src/infra/azure/cloud-init.yaml

az network nsg rule create -g vima-prod --nsg-name vima-nsg -n ssh-meu-ip --priority 100 \
  --access Allow --protocol Tcp --source-address-prefixes $(curl -s https://api.ipify.org)/32 \
  --destination-port-ranges 22
az network nsg rule create -g vima-prod --nsg-name vima-nsg -n web-publico --priority 120 \
  --access Allow --protocol Tcp --source-address-prefixes Internet --destination-port-ranges 80 443
az network public-ip update -g vima-prod -n vima-apiPublicIP --dns-name <nome>
az vm auto-shutdown -g vima-prod -n vima-api --time 0500   # horário em UTC
```

2. Código e segredos, dentro da VM:

```bash
git clone https://github.com/unb-Sistemas-de-Machine-learning/Challenge2_accio.git despensa
cd despensa && cp .env.example .env && chmod 600 .env && nano .env
```

Variáveis obrigatórias no `.env` da produção: `POSTGRES_PASSWORD`, `JWT_SECRET_KEY`
(um valor novo, gerado com `openssl rand -hex 32`), `LLM_API_KEY`,
`LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `HF_USUARIO`, `HF_TOKEN` (um token
**somente de leitura**) e `DOMINIO` (o endereço completo da VM).

3. Banco com as receitas. A restauração vem **antes** da primeira subida completa, com o
   banco ainda vazio. O arquivo de cópia é gerado como descrito em
   [ambiente-docker.md](ambiente-docker.md) e enviado para a VM com `scp`.

```bash
docker compose -f compose.prod.yaml up -d --wait db
docker compose -f compose.prod.yaml exec -T db sh -c \
  'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner --exit-on-error' < receitas.dump
API_HOST_PORT=8000 docker compose -f compose.prod.yaml up -d --wait
```

## Encerrar

Depois da apresentação, apagar o grupo de recursos remove a máquina, o disco e o IP e
encerra toda a cobrança. Isso apaga também o banco da nuvem.

```bash
az group delete -n vima-prod
```

## Riscos e limitações

- **Cadastro aberto.** Qualquer pessoa cria uma conta e usa o chat, que consome a chave
  paga do LLM. Não há limite de uso por pessoa.
- **Notas reais de quem testa.** Podem conter CPF. O app pede para cobrir os dados e
  oferece uma nota sintética de exemplo.
- **Uma máquina só.** Sem redundância, e uma leitura de nota de cada vez usa toda a CPU:
  várias pessoas ao mesmo tempo esperam mais.
- **Sem cópia automática** das contas e da despensa. A cópia existente guarda apenas as
  receitas.
- **Publicação manual**, por SSH. Não há implantação automática a partir do GitHub.
- **Fora do ar quando desalocada.** A VM não liga sozinha ao receber um acesso.
