# Da foto à despensa

![Fluxo da nota: foto, leitura, checagem de nota repetida, porteiro, validação e despensa](assets/docs/vima-docs-fluxo-nota.png)

1. **Foto.** Pela câmera, pela galeria ou anexada no chat.
2. **Leitura.** O Donut ajustado pelo grupo devolve descrição, quantidade e unidade de
   cada item, a data e a chave de acesso. Preços, mercado e CNPJ ficam de fora de
   propósito ([esquema](ocr-esquema.md)).
3. **Nota repetida.** A API compara a chave, a imagem e o conteúdo, para não somar a
   mesma compra duas vezes.
4. **Porteiro.** Marca o que não é alimento. Se for a maioria, avisa que a nota não
   parece de mercado ([como funciona](agentes.md)).
5. **Validação.** A pessoa edita, exclui e confirma.
6. **Despensa.** Só o que foi confirmado é salvo, e as correções ficam registradas.

## Como o modelo foi construído

| Etapa | Documento |
|---|---|
| O que o modelo deve devolver | [Esquema da nota](ocr-esquema.md) |
| Notas de treino | [Gerador](ocr-gerador.md), [catálogo](ocr-catalogo.md) e [dataset](ocr-dataset.md) |
| Treino | [Formato e teste rápido](ocr-treino.md) e [experimentos](ocr-experimentos.md) |
| Guarda de dados e pesos | [Versionamento](ocr-artefatos.md) |
| Uso na API | [Inferência](ocr-inferencia.md) |
| Medição | [Notas reais](ocr-notas-reais.md) e [avaliação](ocr-avaliacao.md) |
