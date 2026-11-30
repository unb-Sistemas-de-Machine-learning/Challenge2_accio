# OCR: esquema JSON da nota

O modelo de OCR recebe a foto da notinha e devolve este JSON. A definição executável está em [`src/ocr/gerador/esquema.py`](../src/ocr/gerador/esquema.py); este documento explica as escolhas.

## Exemplo

```json
{
  "mercado": "SUPERMERCADO EXEMPLO LTDA",
  "cnpj": "12.345.678/0001-90",
  "data": "2026-11-20",
  "itens": [
    {"descricao": "LEITE INT PARM 1L", "quantidade": 2, "unidade": "UN", "preco_unitario": 5.49, "preco_total": 10.98},
    {"descricao": "BANANA PRATA KG", "quantidade": 0.512, "unidade": "KG", "preco_unitario": 7.9, "preco_total": 4.05}
  ],
  "total": 15.03,
  "chave_acesso": "35261112345678000190650010000123410001234512"
}
```

## Campos

| Campo | Tipo | Obrigatório | Observação |
|---|---|---|---|
| `mercado` | texto | sim | Razão social como impressa |
| `cnpj` | texto `00.000.000/0000-00` | não | Formato validado |
| `data` | data ISO (`AAAA-MM-DD`) | sim | A nota imprime `DD/MM/AAAA`; a conversão é do gerador e da avaliação |
| `itens` | lista (mínimo 1) | sim | Ver abaixo |
| `total` | número | sim | Deve ser igual à soma de `preco_total` dos itens |
| `chave_acesso` | 44 dígitos | não | Sem espaços; usada para detectar nota repetida |

Cada item:

| Campo | Tipo | Observação |
|---|---|---|
| `descricao` | texto | **Como impressa** (`LEITE INT PARM 1L`) |
| `quantidade` | número > 0 | Decimal para itens pesados (`0.512`) |
| `unidade` | `UN`, `KG`, `G`, `L`, `ML`, `PCT` ou `CX` | |
| `preco_unitario` | número > 0 | |
| `preco_total` | número > 0 | Deve ser `quantidade × preco_unitario`, com tolerância de 1 centavo |

## Decisões

- **Descrição como impressa (D2).** O modelo aprende a ler, não a interpretar. A normalização (`leite integral`) acontece depois, por consulta a uma tabela de produtos, e pode mudar sem retreinar o modelo.
- **Valores com ponto decimal e datas ISO.** A nota impressa usa vírgula e `DD/MM/AAAA`. A conversão fica no gerador e na avaliação, para o modelo produzir um formato único.
- **Chave de acesso sem espaços.** A nota a imprime em grupos de 4 dígitos. O esquema aceita os espaços na entrada e guarda só os dígitos, o que simplifica a comparação de notas repetidas.
- **Campos opcionais.** `cnpj` e `chave_acesso` podem faltar (nota borrada ou cortada) sem invalidar a leitura dos itens, que é o que importa para a despensa.
- **Sem dado pessoal.** O esquema não tem CPF do consumidor.

## Validações

O esquema recusa a nota quando: a soma dos itens não bate com o total, o preço total de um item não confere com quantidade e preço unitário, a chave não tem 44 dígitos, o CNPJ está fora do formato, a unidade é desconhecida ou não há itens. Essas regras garantem que o dataset sintético esteja sempre coerente.

## Limitações

- Não representa descontos, itens cancelados nem pagamento. Se aparecerem nas notas reais, entram numa versão futura do esquema.
- Valores monetários usam `float` com tolerância de arredondamento, suficiente para este escopo.
