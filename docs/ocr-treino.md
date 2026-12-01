# OCR: formato de saída, avaliação e teste rápido do Donut (S1-11)

O Donut lê a imagem do cupom e **gera texto**, não JSON. Este documento descreve como o nosso JSON vira texto e volta, como medimos o resultado e qual critério decide se seguimos com o Donut.

## Formato gerado pelo modelo

O rótulo é serializado em tags, no código [`treino/formato.py`](../src/ocr/treino/formato.py):

```
<s_data>2026-01-21</s_data>
<s_itens>
  <s_descricao>LEITE INT PARM 1L</s_descricao><s_quantidade>1</s_quantidade><s_unidade>UN</s_unidade>
  <sep/>
  <s_descricao>BANANA PRATA kg</s_descricao><s_quantidade>0.512</s_quantidade><s_unidade>KG</s_unidade>
</s_itens>
<s_chave_acesso>53251184...</s_chave_acesso>
```

(Sem quebras de linha na sequência real.) Decisões:

- **Os campos aparecem na ordem de leitura do cupom** (descrição, quantidade, unidade), e não em ordem alfabética.
- **Itens separados por `<sep/>`.** Uma nota com um único item continua sendo uma lista. O conversor genérico do Donut transforma lista de um item em objeto, o que esconderia erros, e por isso escrevemos o nosso.
- **Quantidades inteiras saem sem `.0`** (`3`, e não `3.0`), com menos tokens para o modelo errar. A avaliação compara números.
- Cada tag é um **token especial** do tokenizador (`tokens_especiais()`), e o prompt da tarefa é `<s_nota>`.

## O que é "JSON válido"

Uma saída é válida quando todas as condições valem: tem `data` e `itens`; cada item tem descrição, quantidade e unidade; e o conjunto passa no esquema Pydantic ([`ocr-esquema.md`](ocr-esquema.md)), com data ISO, quantidade numérica maior que zero e unidade entre as 7 permitidas. Saída truncada, tag faltando ou unidade inventada contam como inválidas.

## Métricas do avaliador

[`treino/avaliacao.py`](../src/ocr/treino/avaliacao.py) recebe os textos gerados e os rótulos e devolve:

| Métrica | Definição |
|---|---|
| `json_valido` | Fração das notas com saída válida |
| `itens_lidos` | Descrições de item acertadas **exatamente**, sobre o total esperado, sem importar a ordem. Nota inválida conta zero |
| `data_correta` | Fração das notas com a data certa |
| `chave_correta` | Fração das notas com a chave de acesso exata |

## Critério de decisão do teste rápido

Decidido em 30/11 (Ângelo): **seguir com o Donut** se, em 20 notas de validação (sementes diferentes das de treino), `json_valido >= 90%` e `itens_lidos >= 50%`. Só JSON válido não basta, porque o modelo pode aprender o formato sem ler o texto. Com 50 notas de treino é um mínimo, e o treino completo deve ficar bem acima disso.

## Limitações

- A comparação de descrição é exata. Um erro de uma letra conta como item não lido, o que é severo. A versão tolerante (distância de edição) fica para a avaliação final (S2-05).
- As notas de validação são sintéticas. O resultado nelas **não** estima o desempenho nas notas reais, que só entram no teste final (S2-04 e S2-05).
