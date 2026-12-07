# OCR: conjunto real de teste (S2-04)

Cerca de 20 notas fiscais reais, fotografadas por integrantes e familiares, servem para medir o OCR fora do mundo sintético (S2-05). O resultado é **indicativo**: são poucas notas e poucos itens, e não dá para tirar conclusão estatística firme com elas.

## Regras que não mudam

- **Só teste.** As notas reais nunca entram no treino nem na validação do modelo.
- **Fora do Git, da conversa com o Claude e do Hugging Face.** A pasta fica no computador de quem anota, em outro lugar que não o repositório, e o caminho vem da variável de ambiente `NOTAS_REAIS_DIR`. O comando recusa uma pasta que esteja dentro de um repositório Git.
- **Dados pessoais cobertos sempre que possível.** Antes de salvar a foto, cubra CPF, nome, endereço e qualquer outro dado pessoal. O que o app precisa ler (data, itens, chave de acesso) continua legível. Foto sem borrar é aceita com **aviso**, porque não sai do computador de quem anota (decisão de 06/12; ver Limitações). A foto não pode ter localização nos metadados; o validador recusa quem tiver.

## Como organizar

Uma pasta plana, com uma foto e um JSON de mesmo nome para cada nota:

```
$NOTAS_REAIS_DIR/
  nota_01.jpg
  nota_01.json
  nota_02.jpg
  nota_02.json
```

Formatos de foto aceitos: JPEG, PNG e WebP. Foto do iPhone em HEIC precisa ser convertida antes (no Mac: `sips -s format jpeg nota_01.HEIC --out nota_01.jpg`).

Para não digitar o JSON do zero, gere um esqueleto ao lado de cada foto que ainda não tem anotação (o comando nunca sobrescreve um JSON existente):

```bash
python -m conjunto_real esqueleto --anotado-por Angelo
```

O esqueleto é recusado pelo validador até ser preenchido (data `AAAA-MM-DD` e descrição vazia).

Alternativa mais rápida, usada em 06/12: o modelo escreve a própria leitura como **rascunho**, e quem anota corrige olhando a foto:

```bash
python -m conjunto_real pre-anotar --adaptador ../../weights/ocr/r7 --dispositivo mps
```

O rascunho vem com `anotado_por` vazio e `pre_anotada_pelo_modelo: true`. Só passa no validador depois que alguém corrige e assina, para nenhuma nota entrar na medição sem revisão. Quando o modelo não consegue ler a foto, o rascunho é um esqueleto. **Viés:** a medição roda o mesmo modelo, que devolve a mesma leitura. Um erro que escapar da correção conta como acerto, e por isso o relatório conta as notas pré-anotadas (`avisos.pre_anotada`).

## O JSON de cada nota

Os três primeiros campos são o esquema do OCR ([`ocr-esquema.md`](ocr-esquema.md)); `anotado_por` e `dados_pessoais_borrados` são de controle e obrigatórios; `conferido_por` e `enquadramento` são opcionais. Exemplo com dados inventados:

```json
{
  "data": "2026-11-20",
  "itens": [
    {"descricao": "LEITE INT PARM 1L", "quantidade": 2, "unidade": "UN"},
    {"descricao": "BANANA PRATA kg", "quantidade": 0.512, "unidade": "KG"}
  ],
  "chave_acesso": "35261112345678000190650010000123410001234512",
  "anotado_por": "Ana",
  "conferido_por": "Bruno",
  "dados_pessoais_borrados": true
}
```

Como anotar:

- `descricao`: **exatamente como impressa** na nota, com as abreviações do mercado (D2). Não normalize nem corrija.
- `quantidade` e `unidade`: as da linha do item. Unidades aceitas: `UN`, `KG`, `G`, `L`, `ML`, `PCT`, `CX`. Item pesado usa decimal com ponto (`0.512`).
- `chave_acesso`: os 44 dígitos, com ou sem espaços. Se a chave não aparecer ou estiver ilegível na foto, use `null`.
- `data`: a data de emissão, em `AAAA-MM-DD`. Só pode faltar quando `enquadramento` for `so_itens`.
- `enquadramento`: `"inteira"` (padrão, a foto mostra a nota toda, com a data) ou `"so_itens"` (foto que pega só o trecho dos itens). Serve para medir à parte o que o app vai receber de usuários que fotografam só os itens; vale incluir três ou quatro notas assim, de propósito.
- Preço, total, mercado e CNPJ **não** entram (D18).
- `conferido_por`: **outra pessoa** que `anotado_por`, que compara o JSON com a foto, item por item. Se ninguém conferiu, use `null`: a nota entra com aviso. Nunca o mesmo nome de quem anotou.
- `dados_pessoais_borrados`: `true` só depois de olhar a foto; `false` se os dados ficaram visíveis (entra com aviso). É uma declaração, não uma verificação automática.

## Validar

```bash
cd src/ocr
export NOTAS_REAIS_DIR=/caminho/fora/do/repositorio/notas_reais
python -m conjunto_real validar
```

O comando confere, para cada nota: a dupla foto e JSON; se a foto abre e não tem GPS; o esquema (data, itens, unidades, quantidade maior que zero, chave de 44 dígitos); os campos de controle; que quem confere não é quem anotou; e que duas notas não repetem a chave de acesso. Foto sem borrar e nota sem conferência viram **avisos**: não bloqueiam, mas aparecem na saída e são contados no relatório da medição real (`avisos.sem_borrar` e `avisos.sem_conferencia`). Imprime só o nome do arquivo e o problema, nunca o conteúdo da nota. Termina com código `0` se está tudo certo, `1` se há problemas e `2` se a pasta não está configurada.

```
nota_03.json: data: Input should be a valid date or datetime...
nota_07.jpg: falta o JSON com o mesmo nome
aviso, nota_01.json: anotação sem conferência por uma segunda pessoa
19 nota(s) válida(s), 142 itens, 2 problema(s), 1 aviso(s). Meta: 20 notas.
```

## Para a avaliação (S2-05)

`carregar_conjunto_real(pasta)` (em `conjunto_real/conjunto.py`) devolve as amostras no mesmo formato do treino (`Amostra`: imagem e rótulo) e o enquadramento de cada uma, e falha se houver qualquer problema. A medição é feita por `python -m medicao` ([`ocr-avaliacao.md`](ocr-avaliacao.md)). Assim a avaliação do conjunto real usa o mesmo avaliador do sintético, e os dois resultados são reportados **separados**.

## Limitações

- Vinte notas dão uma medida grosseira: uma nota a mais ou a menos muda a fração de notas 100% corretas em cinco pontos.
- O validador não vê a imagem: que os dados pessoais estão cobertos é palavra de quem conferiu.
- **Conjunto de 06 e 07/12:** 14 fotos separadas e 13 notas na medição (uma saiu por repetir a chave de acesso de outra). 5 foram digitadas do zero e 8 pré-anotadas pelo modelo e corrigidas. Duas unidades `PC` (peça), fora do esquema, foram anotadas como `UN`. Anotadas só pelo Ângelo, sem conferência por uma segunda pessoa e sem borrar os dados pessoais. Para reduzir o risco, as fotos ficam apenas no computador dele, fora do repositório, e a medição só imprime métricas e descrições de itens. Erros de anotação não conferidos podem aparecer como erro do modelo; o número é indicativo e sai com essa ressalva.
- O esquema não tem desconto nem item cancelado (D18); se uma nota real tiver, anote só os itens que valem e registre na conversa do grupo.
