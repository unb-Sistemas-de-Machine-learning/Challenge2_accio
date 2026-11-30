# OCR: esquema JSON da nota

O modelo de OCR recebe a foto da notinha e devolve este JSON. A definição executável está em [`src/ocr/gerador/esquema.py`](../src/ocr/gerador/esquema.py); este documento explica as escolhas.

## Exemplo

```json
{
  "data": "2026-11-20",
  "itens": [
    {"descricao": "LEITE INT PARM 1L", "quantidade": 2, "unidade": "UN"},
    {"descricao": "BANANA PRATA KG", "quantidade": 0.512, "unidade": "KG"}
  ],
  "chave_acesso": "35261112345678000190650010000123410001234512"
}
```

## Campos

| Campo | Tipo | Obrigatório | Observação |
|---|---|---|---|
| `data` | data ISO (`AAAA-MM-DD`) | sim | A nota imprime `DD/MM/AAAA`; a conversão é do gerador e da avaliação |
| `itens` | lista (mínimo 1) | sim | Ver abaixo |
| `chave_acesso` | 44 dígitos | não | Sem espaços; usada para detectar nota repetida |

Cada item:

| Campo | Tipo | Observação |
|---|---|---|
| `descricao` | texto | **Como impressa** (`LEITE INT PARM 1L`) |
| `quantidade` | número > 0 | Decimal para itens pesados (`0.512`) |
| `unidade` | `UN`, `KG`, `G`, `L`, `ML`, `PCT` ou `CX` | |

## Decisões

- **Minimização de dados.** O esquema guarda só o que o aplicativo usa: o que foi comprado, em que quantidade e quando. Nome do mercado, CNPJ, preços e total ficam de fora: não servem à despensa e cada dado a mais é um dado a proteger (LGPD, princípio da necessidade). As notas continuam mostrando esses campos na imagem; o modelo apenas não os devolve.
- **Descrição como impressa (D2).** O modelo aprende a ler, não a interpretar. A normalização (`leite integral`) acontece depois, por consulta a uma tabela de produtos, e pode mudar sem retreinar o modelo.
- **Saída curta.** Sem preços nem identificação do mercado, a sequência que o Donut gera é menor e há menos números para errar, o que facilita o treino.
- **Datas ISO.** A nota impressa usa `DD/MM/AAAA`. A conversão fica no gerador e na avaliação, para o modelo produzir um formato único.
- **Chave de acesso sem espaços.** A nota a imprime em grupos de 4 dígitos. O esquema aceita os espaços na entrada e guarda só os dígitos, o que simplifica a comparação de notas repetidas.
- **Chave de acesso opcional.** Pode faltar (nota borrada ou cortada) sem invalidar a leitura dos itens, que é o que importa para a despensa.
- **Sem CPF do consumidor.**

## Validações

O esquema recusa a nota quando: a chave não tem 44 dígitos, a unidade é desconhecida, a quantidade não é positiva ou não há itens.

## Limitações

- **A chave de acesso carrega o CNPJ do emissor** (dígitos 7 a 20, por definição da NFC-e). Ao guardar a chave, o CNPJ do estabelecimento continua recuperável. É um dado de pessoa jurídica, e a chave é necessária para detectar nota repetida, então a mantivemos.
- **Nota repetida:** se a chave estiver ilegível, a ingestão (S2-07) só pode recorrer à data e aos itens, o que é menos confiável.
- **O histórico de compras de um usuário é dado pessoal.** O MVP tem um usuário único e não tem login (decisão D14); em um produto real, seria preciso consentimento, controle de acesso e política de retenção.
- Não representa descontos, itens cancelados nem pagamento. As notas reais do grupo não os têm; se surgirem, entram numa versão futura.
- Sem preços, o aplicativo não permite análise de gasto.
