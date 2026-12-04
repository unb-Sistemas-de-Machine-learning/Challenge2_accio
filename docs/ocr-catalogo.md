# OCR: catálogo de produtos do gerador sintético

O dataset de treino do OCR é sintético: o código sorteia notas a partir de um **catálogo de produtos** e um renderizador desenha o cupom. O catálogo fica em [`src/ocr/gerador/dados/catalogo.csv`](../src/ocr/gerador/dados/catalogo.csv) e é lido por [`catalogo.py`](../src/ocr/gerador/catalogo.py).

## Por que um catálogo, e não um LLM por nota

| | Catálogo uma vez + sorteio | LLM por nota |
|---|---|---|
| Custo | Quase nulo | Uma chamada por nota (milhares) |
| Reprodutibilidade | Mesma semente, mesmas notas | Respostas diferentes a cada execução |
| Coerência | Calculada por código | Pode errar contas e formatos |
| Revisão | Humana, sobre uma lista pequena | Impraticável |

O LLM entra uma vez, para gerar e ampliar o catálogo. O código faz o resto, e por isso o dataset é determinístico e auditável.

## Como o catálogo é montado

Cada linha do CSV é um **produto-base** e é expandida em várias descrições impressas, combinando abreviações, marcas, tamanhos e variantes:

| Coluna | Exemplo | Uso |
|---|---|---|
| `nome_normalizado` | `leite integral` | Ponte para a TBCA e para a despensa (não entra no rótulo do OCR) |
| `categoria` | `laticinios_frios` | Agrupamento |
| `unidade` | `UN`, `KG` | Unidade como impressa no cupom: embalado `UN`, pesável `KG` |
| `preco_min`, `preco_max` | `4.5`, `7.5` | Faixa usada só para desenhar o cupom |
| `abreviacoes` | `LEITE INT\|LT INT` | Como o item aparece abreviado |
| `marcas` | `PARM\|ITAMBE` | Opcional; a descrição também é gerada sem marca |
| `tamanhos` | `1L\|1KG` | Opcional |
| `variantes` | `TRAD\|ORIG\|CONG\|PET\|BDJ` | Opcional; sufixos e embalagens |

Regras de expansão, aprendidas dos padrões de cupons reais:

- **Ordem variável.** Marca, tamanho e variante aparecem em ordens diferentes (`REFRI COLA PEPSI 2L ORIG` e `REFRI COLA ORIG PEPSI 2L`).
- **Marca e variante opcionais.** Cupons reais trazem itens só com o nome (`MAMINHA KG`).
- **Pesáveis** ganham o sufixo `KG`, `kg` ou nenhum.
- **`kg` minúsculo** nos tamanhos (`1KG` e `1kg`), como em parte dos cupons reais.
- Descrições com palavra repetida em sequência são descartadas.

O resultado atual é de cerca de **5,4 mil descrições** a partir de **185 produtos-base**. O sorteio das notas deve escolher o **produto-base** primeiro e a descrição depois, para que produtos com muitas combinações não dominem o dataset.

## Decisões

- **Só alimentos.** Limpeza, higiene, gelo e bebida alcoólica ficaram de fora, por decisão do grupo. Consequência: o dataset não ensina o modelo a ver esses itens, e a separação do que "não é alimento" fica a cargo do agente de Inventário, que pode precisar tratar nota de farmácia ou de restaurante (issue S3-01).
- **Estilo de cupom.** Maiúsculas, sem acento, até 48 caracteres, com `kg` minúsculo permitido, validado por teste.
- **Preços só para desenhar.** A faixa de preço existe para o cupom parecer real e não entra no rótulo (ver `docs/ocr-esquema.md`).
- **Padrões, não linhas.** O catálogo foi calibrado com os padrões observados em notas reais (ordem, abreviações, sufixos, comprimento), sem copiar linhas literais. Isso mantém as notas reais de teste (S2-04) independentes do treino.

## Limitações

- As abreviações vêm do padrão de cupons brasileiros e de uma amostra pequena de notas de poucos mercados. Outros mercados podem abreviar de outro jeito; as notas reais de teste (S2-04) medirão esse descompasso.
- 185 produtos-base cobrem o essencial de uma despensa, mas não toda a variedade de um supermercado.
- Marcas aparecem como nome impresso na nota, apenas para realismo.
- Há mais produtos de carne que de outras categorias, porque a amostra real tem esse viés.
