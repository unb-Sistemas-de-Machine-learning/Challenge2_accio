# Produção na Azure

A API, os agentes, a busca de receitas, o modelo de OCR e o PostgreSQL rodam numa única
máquina virtual (VM) na Azure, com Docker Compose. O app no celular fala com ela. O
Airflow não vai para a nuvem: roda no computador local, e a produção recebe uma cópia
das receitas já processadas.

```
celular (Expo Go) ──HTTP :8000──► VM vima-api (São Paulo)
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

## Serviços

O arquivo [`compose.prod.yaml`](../compose.prod.yaml) define três serviços:

- `db`: PostgreSQL com as extensões `vector` e `pg_trgm`, sem porta exposta para fora.
- `preparar`: roda uma vez a cada subida. Aplica as migrações, o esquema das receitas e
  baixa os modelos de busca.
- `api`: inicia só depois que `preparar` termina com sucesso. Baixa os pesos do OCR do
  Hugging Face na versão de `OCR_REVISAO`.

## Medições (08/12/2026)

| O que | Resultado |
|---|---|
| Construção da imagem na VM | 3 min |
| Cadastro e login | 0,2 s |
| Chat com sugestão de 3 receitas | 16 s |
| Leitura de uma nota sintética | 19 s |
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
curl http://<IP-da-VM>:8000/health
```

- A VM é desalocada automaticamente todo dia às 02h (horário de Brasília).
- Desligar por dentro do sistema (`shutdown`) **não** para a cobrança; é preciso
  desalocar.
- Disco e IP fixo continuam cobrando com a VM desalocada.

O app aponta para a produção pela variável `EXPO_PUBLIC_API_URL`:

```bash
cd src/app && EXPO_PUBLIC_API_URL=http://<IP-da-VM>:8000 npx expo start -c
```

## Acesso pela rede

As portas 22 (SSH) e 8000 (API) aceitam apenas um endereço IP. Ao mudar de rede, é
preciso atualizar as duas regras:

```bash
MEU_IP=$(curl -s https://api.ipify.org)
for regra in ssh-meu-ip api-meu-ip; do
  az network nsg rule update -g vima-prod --nsg-name vima-nsg -n $regra \
    --source-address-prefixes $MEU_IP/32
done
```

O celular precisa sair para a internet pelo mesmo IP (a mesma rede Wi-Fi, não os dados
móveis). Se a rede da apresentação usar vários IPs de saída, a alternativa é abrir a
porta 8000 para qualquer origem só durante a demonstração, com
`--source-address-prefixes Internet` na regra `api-meu-ip`, e restringir de novo depois.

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

MEU_IP=$(curl -s https://api.ipify.org)
az network nsg rule create -g vima-prod --nsg-name vima-nsg -n ssh-meu-ip --priority 100 \
  --access Allow --protocol Tcp --source-address-prefixes $MEU_IP/32 --destination-port-ranges 22
az network nsg rule create -g vima-prod --nsg-name vima-nsg -n api-meu-ip --priority 110 \
  --access Allow --protocol Tcp --source-address-prefixes $MEU_IP/32 --destination-port-ranges 8000
az vm auto-shutdown -g vima-prod -n vima-api --time 0500   # horário em UTC
```

2. Código e segredos, dentro da VM:

```bash
git clone https://github.com/unb-Sistemas-de-Machine-learning/Challenge2_accio.git despensa
cd despensa && cp .env.example .env && chmod 600 .env && nano .env
```

Variáveis obrigatórias no `.env` da produção: `POSTGRES_PASSWORD`, `JWT_SECRET_KEY`,
`LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `HF_USUARIO` e `HF_TOKEN`
(um token **somente de leitura**).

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

- **Sem HTTPS.** Senhas, token de acesso e fotos de notas trafegam sem criptografia. A
  restrição por IP reduz a exposição, mas não substitui o certificado. Para uso real
  seria obrigatório um domínio com TLS.
- **Uma máquina só.** Sem redundância: se a VM cair, o app para.
- **Sem cópia automática** das contas e da despensa. A cópia existente guarda apenas as
  receitas.
- **Publicação manual**, por SSH. Não há implantação automática a partir do GitHub.
- **Acesso preso a um IP**, que precisa ser atualizado a cada troca de rede.
