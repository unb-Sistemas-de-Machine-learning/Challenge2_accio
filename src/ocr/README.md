# ocr

Modelo que lê a foto da notinha e devolve os itens em **JSON** (imagem para JSON).

## O que já está aqui
- **Esquema do JSON** da nota: `gerador/esquema.py` ([doc](../../docs/ocr-esquema.md)).
- **Catálogo de produtos** e carregador: `gerador/dados/catalogo.csv` ([doc](../../docs/ocr-catalogo.md)).
- **Gerador de notas sintéticas** ([doc](../../docs/ocr-gerador.md)): sorteia a nota a partir do catálogo com semente fixa, compõe o cupom em três layouts de NFC-e, desenha a imagem e a degrada como uma foto de celular.
- **Comando de lote**: imagens, `metadata.jsonl` no formato do Donut e manifesto.
- **Dataset v1** com divisão em treino, validação e teste sem sobreposição e verificação de vazamento: `python -m gerador.dataset` ([doc](../../docs/ocr-dataset.md)).
- **Inferência** (`inferencia/`): `python -m inferencia --adaptador ... --imagens ...` lê fotos com o adaptador treinado e mede o tempo ([doc](../../docs/ocr-inferencia.md)).
- **Treino do Donut com LoRA** (`treino/`), avaliador e os notebooks do Colab (S1-11) e do Kaggle (curva da S2-03) ([doc](../../docs/ocr-treino.md)). Decisão da S1-11: seguir com o Donut.
- **Dataset e pesos fora do Git**: `python -m artefatos` publica e baixa no Hugging Face Hub privado, com versão por tag e verificação de hash ([doc](../../docs/ocr-artefatos.md)).
- **Notas reais de teste** (`conjunto_real/`): `python -m conjunto_real esqueleto` cria o JSON em branco de cada foto e `python -m conjunto_real validar` confere as anotações das ~20 notas reais contra o esquema, lendo `NOTAS_REAIS_DIR` ([doc](../../docs/ocr-notas-reais.md)).
- **Avaliação final** (`medicao/`): `python -m medicao --adaptador ... sintetico|real` mede itens, quantidade, unidade, data, chave e notas 100% corretas, separando o conjunto sintético das notas reais ([doc](../../docs/ocr-avaliacao.md)).
- **Registro dos experimentos**: cada rodada de treino, o que mudou e o resultado, em [`docs/ocr-experimentos.md`](../../docs/ocr-experimentos.md).

## Como rodar
```bash
cd src/ocr
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
python -m gerador.lote --saida ../../data/ocr/v0 --quantidade 50
```

## O que vai ficar aqui
- **Treino grande** com curva de aprendizado de 500, 1.000 e 2.000 notas (S2-03).
- **Avaliação final:** acerto por campo e fração de notas 100% corretas, **sintético e real separados** (S2-05).
- Código de inferência usado pela API.

## Ferramentas
- Candidato de modelo: **Donut** (visão para texto estruturado).
- **LoRA** (fine-tuning leve, sem GPU local). Não treinamos do zero.
- Hugging Face Transformers e PEFT, PyTorch (a partir do treino).
- Colab ou Kaggle para treinar.
- Pillow, NumPy e qrcode para o gerador.

## Planejamento do treino
- Primeiro treino com 2 a 3 mil notas sintéticas.
- Curva de aprendizado com 500, 1.000 e 2.000.
- Teste rápido inicial (S1-11): o Donut aprende o formato com 50 notas?

## Dados que NÃO entram no Git
- **Notas reais** (cerca de 20, borradas): só teste, resultado indicativo, **nunca** em treino. Ficam fora do repositório, na pasta de `NOTAS_REAIS_DIR`.
- **Dataset sintético e pesos**: fora do Git, versionados (issue S2-02). Já cobertos pelo `.gitignore`.
- O que **entra** no Git: o catálogo (CSV pequeno) e as fontes livres do renderizador, com as licenças.

## Frente
OCR (Matheus e Ângelo).
