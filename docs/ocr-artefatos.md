# OCR: guardar e baixar o dataset e os pesos (S2-02)

O dataset sintético (533 MB na versão v1) e os pesos treinados do OCR **não entram no Git**. Ficam no **Hugging Face Hub, em repositórios privados**, com versão por tag e um comando para baixar e verificar. O código está em [`src/ocr/artefatos/`](../src/ocr/artefatos/).

## Decisão: Hugging Face Hub privado (D6)

| | Hugging Face Hub privado | Amazon S3 | Google Drive |
|---|---|---|---|
| Custo | Grátis para o nosso tamanho (confira o limite privado do plano da conta) | Cobra por armazenamento e transferência, e usa parte dos ~US$ 3 do orçamento | Grátis |
| Versão | Tag no repositório (`v1`, `r3`) | Versionamento do bucket, mais manual | Não tem |
| Baixar no Colab, Kaggle e API | Um comando, token em segredo | Exige credencial AWS dentro do Colab | Exige login interativo; a API não baixa de forma simples |
| Integra com o treino | Sim (`huggingface_hub`, já usado pelo `transformers`) | Pede cliente e credenciais extras | Não |

Escolhido em 01/12 pelo Ângelo, na **conta pessoal** dele. O risco é depender de uma conta e de um token; o código não guarda nenhum dos dois.

## O que fica onde

| Repositório (privado) | Tipo | Conteúdo | Versões |
|---|---|---|---|
| `<usuario>/despensa-notas-sinteticas` | dataset | Pastas `train/`, `validation/` e `test/` (`imagens/` e `metadata.jsonl`), `manifesto.jsonl`, `dataset.json` e um cartão `README.md` | Tag por versão: `v1`, `v2`... |
| `<usuario>/despensa-ocr-donut` | modelo | Adaptador LoRA (`adapter_config.json`, `adapter_model.safetensors`) e um cartão `README.md` | Tag pelo id da rodada: `r3`, e as seguintes de [`ocr-experimentos.md`](ocr-experimentos.md) |

Os pesos são **só o adaptador**, com as linhas novas do vocabulário. Para usá-los, é preciso o modelo base `naver-clova-ix/donut-base-finetuned-cord-v2` e o vocabulário estendido, o que o código de [`treino/donut.py`](../src/ocr/treino/donut.py) faz.

## Regras de segurança do código

- **O repositório precisa ser privado.** A API do Hub cria repositório **público por padrão** e ignora o pedido de privacidade se o repositório já existe. O código pede privado e depois **confere**; se o repositório for público, recusa publicar.
- **Versão publicada não muda.** Recusa publicar uma tag que já existe. Corrigir um dataset significa publicar a versão seguinte.
- **Só publica dataset íntegro.** Antes de enviar, relê o disco: confere a versão do `dataset.json`, o hash do manifesto, o hash de cada imagem e a ausência de vazamento entre as divisões. Ao baixar, repete a mesma verificação.
- **Pesos:** só publica se existirem os dois arquivos do adaptador.
- **Token só por ambiente.** O código nunca recebe o token como argumento nem o imprime. Vale `hf auth login` (fica no computador) ou a variável `HF_TOKEN`.

## Passo a passo (uma vez)

1. Crie a conta em huggingface.co e um token em *Settings > Access Tokens*. No computador, use um token com permissão de **escrita**. No Colab e na API, use outro, **só de leitura** (menor privilégio).
2. Entre no computador: `hf auth login` (o token fica guardado localmente, fora do Git). Se preferir variáveis, copie `HF_USUARIO` e `HF_TOKEN` do `.env.example` para o `.env`.
3. Para os pesos, baixe a pasta do adaptador do Google Drive para `weights/ocr/r3/` (a pasta `weights/` é ignorada pelo Git).

## Comandos

Rodar de dentro de `src/ocr`. O usuário vem de `--usuario`, depois de `HF_USUARIO` e por último do login.

```bash
# publicar (no computador, com token de escrita)
python -m artefatos publicar-dataset --pasta ../../data/ocr/v1 --versao v1
python -m artefatos publicar-pesos --pasta ../../weights/ocr/r3 --versao r3 \
    --descricao "R3 da S1-11: 300 notas, 20 épocas, JSON válido 95% e itens lidos 61% na validação"

# baixar (computador, Colab ou API, com token de leitura)
python -m artefatos baixar-dataset --versao v1 --destino ../../data/ocr/v1
python -m artefatos baixar-pesos --versao r3 --destino ../../weights/ocr/r3
```

`baixar-dataset` termina com a verificação completa; se qualquer arquivo estiver diferente do manifesto, falha com a lista de problemas.

No Colab, guarde o token em *Segredos* com o nome `HF_TOKEN` e, antes do comando:

```python
import os
from google.colab import userdata

os.environ["HF_TOKEN"] = userdata.get("HF_TOKEN")
os.environ["HF_USUARIO"] = "<usuario>"
```

## Limitações

- O acesso depende de uma conta pessoal. Quem precisar baixar usa um token de leitura do Ângelo ou é adicionado como colaborador nos dois repositórios.
- O limite de armazenamento privado é do plano da conta; o dataset v1 (533 MB) e o adaptador (poucos MB) cabem folgadamente, mas datasets maiores merecem uma conferência.
- **Limite de requisições do Hub:** o dataset v1 tem 2.510 arquivos, e a conta gratuita aceita 1.000 requisições a cada 5 minutos. Na primeira tentativa de download o Hub respondeu 429 (`Too Many Requests`); esperar cerca de 5 minutos e repetir o mesmo comando retoma de onde parou. Se isso incomodar nos treinos, o caminho é empacotar cada divisão num arquivo só numa versão futura (`v2`).
- Os testes usam um Hub simulado. A publicação e o download reais são verificados à mão, e o resultado está registrado abaixo.
- O carregamento do adaptador para servir o modelo na API é da S2-06; esta etapa só publica e baixa.

## Verificação real

Em 01/12/2026, na conta `ang3lol` (repositórios privados):

| Item | Comando | Resultado |
|---|---|---|
| Dataset `v1` | `publicar-dataset --pasta ../../data/ocr/v1 --versao v1` | Publicado em `ang3lol/despensa-notas-sinteticas` (2.510 arquivos, 533 MB) |
| Pesos `r3` | `publicar-pesos --pasta ../../weights/ocr/r3 --versao r3` | Publicado em `ang3lol/despensa-ocr-donut` |
| Download do dataset | `baixar-dataset --versao v1 --destino <pasta limpa>` | "baixado e verificado" (hash do manifesto, de cada imagem e ausência de vazamento) em 2 min 24 s, depois de esperar o limite de requisições liberar |
| Download dos pesos | `baixar-pesos --versao r3 --destino <pasta limpa>` | `adapter_config.json` e `adapter_model.safetensors` presentes, em 3 s |

Problemas encontrados na primeira execução, para quem repetir: uma variável `HF_TOKEN` com caracteres inválidos sobrepunha o login salvo (`unset HF_TOKEN` resolveu), e o token de tipo *fine-grained* precisa das permissões de escrita e de criar repositórios.
