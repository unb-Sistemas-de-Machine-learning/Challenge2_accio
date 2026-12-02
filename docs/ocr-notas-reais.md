# OCR: conjunto real de teste (S2-04)

Cerca de 20 notas fiscais reais, fotografadas por integrantes e familiares, servem para medir o OCR fora do mundo sintético (S2-05). O resultado é **indicativo**: são poucas notas e poucos itens, e não dá para tirar conclusão estatística firme com elas.

## Regras que não mudam

- **Só teste.** As notas reais nunca entram no treino nem na validação do modelo.
- **Fora do Git, da conversa com o Claude e do Hugging Face.** A pasta fica no computador de quem anota, em outro lugar que não o repositório, e o caminho vem da variável de ambiente `NOTAS_REAIS_DIR`. O comando recusa uma pasta que esteja dentro de um repositório Git.
- **Nenhum dado pessoal visível.** Antes de salvar a foto, cubra CPF, nome, endereço e qualquer outro dado pessoal. O que o app precisa ler (data, itens, chave de acesso) continua legível. A foto também não pode ter localização nos metadados; o validador recusa quem tiver.

## Como organizar

Uma pasta plana, com uma foto e um JSON de mesmo nome para cada nota:

```
$NOTAS_REAIS_DIR/
  nota_01.jpg
  nota_01.json
  nota_02.jpg
  nota_02.json
```

Formatos de foto aceitos: JPEG, PNG e WebP.

## O JSON de cada nota

Os três primeiros campos são o esquema do OCR ([`ocr-esquema.md`](ocr-esquema.md)); `anotado_por`, `conferido_por` e `dados_pessoais_borrados` são de controle e obrigatórios; `enquadramento` é opcional. Exemplo com dados inventados:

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
- `conferido_por` precisa ser **outra pessoa** que `anotado_por`: quem confere compara o JSON com a foto, item por item.
- `dados_pessoais_borrados`: só `true`, e só depois de olhar a foto. É uma declaração de quem confere, não uma verificação automática.

## Validar

```bash
cd src/ocr
export NOTAS_REAIS_DIR=/caminho/fora/do/repositorio/notas_reais
python -m conjunto_real validar
```

O comando confere, para cada nota: a dupla foto e JSON; se a foto abre e não tem GPS; o esquema (data, itens, unidades, quantidade maior que zero, chave de 44 dígitos); os campos de controle; que quem confere não é quem anotou; e que duas notas não repetem a chave de acesso. Imprime só o nome do arquivo e o problema, nunca o conteúdo da nota. Termina com código `0` se está tudo certo, `1` se há problemas e `2` se a pasta não está configurada.

```
nota_03.json: data: Input should be a valid date or datetime...
nota_07.jpg: falta o JSON com o mesmo nome
19 nota(s) válida(s), 142 itens, 2 problema(s). Meta: 20 notas.
```

## Para a avaliação (S2-05)

`carregar_conjunto_real(pasta)` (em `conjunto_real/conjunto.py`) devolve as amostras no mesmo formato do treino (`Amostra`: imagem e rótulo) e o enquadramento de cada uma, e falha se houver qualquer problema. A medição é feita por `python -m medicao` ([`ocr-avaliacao.md`](ocr-avaliacao.md)). Assim a avaliação do conjunto real usa o mesmo avaliador do sintético, e os dois resultados são reportados **separados**.

## Limitações

- Vinte notas dão uma medida grosseira: uma nota a mais ou a menos muda a fração de notas 100% corretas em cinco pontos.
- O validador não vê a imagem: que os dados pessoais estão cobertos é palavra de quem conferiu.
- O esquema não tem desconto nem item cancelado (D18); se uma nota real tiver, anote só os itens que valem e registre na conversa do grupo.
