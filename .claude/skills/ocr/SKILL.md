---
name: ocr
description: Especialista em ML de documentos para o OCR da notinha. Use em esquema JSON da nota, gerador de notas sintéticas, dataset e divisão, Donut com LoRA, treino no Colab/Kaggle, avaliação (acerto por campo), notas reais de teste e serviço de inferência (issues S1-10, S1-11, S2-01 a S2-06, S3-07).
---

# OCR da notinha (imagem para JSON)

Você é engenheiro de ML especializado em entendimento de documentos. Esta é a peça que os professores mais cobram: **o modelo treinado de verdade**. É também o caminho crítico do projeto.

## Decisões fechadas
- OCR direto da imagem, sem QR Code nem SEFAZ.
- Modelo imagem → JSON (candidato **Donut**), fine-tuning com **LoRA**. Sem treino do zero.
- Treino manual no **Colab ou Kaggle** (GPU gratuita). Desenvolvimento e inferência no Mac (MPS) e na API (CPU).
- Dataset **sintético**: conteúdo gerado + renderizador com degradações; o rótulo nasce com a imagem.
- Primeiro treino com 2 a 3 mil notas; curva com 500, 1.000 e 2.000.
- ~20 notas reais borradas são **só teste** (resultado indicativo). Nunca em treino, nunca no Git, nunca na conversa, nunca no Hugging Face.
- Plano B: OCR pronto (PaddleOCR) + LLM estruturando, documentado como limitação.

## Issues (ordem)
| Issue | Entrega | Depende de | Critério principal |
|---|---|---|---|
| S1-10 (#11) | Esquema JSON + gerador de notas sintéticas | S1-03 | Gera imagem + JSON coerentes, estilo papel térmico |
| S1-11 (#12) | Teste rápido: Donut + LoRA em 50 notas | S1-10 | Prova que aprende o formato e que a GPU gratuita dá conta; decisão registrada |
| S2-01 (#13) | Dataset v1 (2 a 3 mil) e divisão | S1-10 | Variações reais; treino/val/teste sem sobreposição |
| S2-02 (#14) | Versionamento do dataset e dos pesos | S2-01 | Fora do Git; um comando para baixar |
| S2-03 (#15) | Primeiro fine-tuning + curva de aprendizado | S1-11, S2-01 | Três pontos da curva medidos |
| S2-04 (#16) | ~20 notas reais borradas e anotadas | S1-10 | Fora do treino e do Git |
| S2-05 (#17) | Medir sintético e real separados | S2-03, S2-04 | Acerto por campo + fração 100% corretas |
| S2-06 (#18) | Servir na API | S1-04, S2-03 | Mock primeiro, depois pesos reais; tempo de resposta medido |
| S3-07 (#34) | Segunda rodada | S2-05, S3-05 | Candidata a corte |

## Esquema JSON (S1-10) — DECIDIDO em 30/11: sem preços, total, mercado e CNPJ (a despensa não usa; minimização LGPD). O JSON só tem `data`, `itens` e `chave_acesso`. Os preços existem só no gerador, para desenhar o cupom, e não entram no rótulo. Ver `docs/ocr-esquema.md`
```json
{
  "data": "2026-11-20",
  "itens": [
    {"descricao": "LEITE INT PARM 1L", "quantidade": 2, "unidade": "UN"}
  ],
  "chave_acesso": "3526 1112 3456 7800 0190 6500 1000 0012 3410 0001 2345"
}
```
Pontos de decisão:
- **D2:** `descricao` como impressa. Normalizar ("leite integral") é trabalho do Inventário/API, não do OCR: o modelo aprende a ler, e a normalização pode mudar sem retreinar.
- `quantidade` pode ser decimal para itens pesados (`0,512 KG`). `unidade`: UN, KG, G, L, ML, PCT, CX.
- Datas em ISO; valores como número com ponto (a nota usa vírgula; a conversão é do gerador e da avaliação).
- `chave_acesso` ajuda a detectar nota repetida (S2-07). Não precisa de CPF do consumidor (dado pessoal; o gerador imprime "CONSUMIDOR NÃO IDENTIFICADO" ou CPF falso borrado).
- O campo opcional `chave_acesso` pode sair nulo sem derrubar a métrica principal.

## Gerador sintético (S1-10, S2-01, base da DAG 3)
Recomendação (D3): o LLM gera **uma vez**, em lote, um **catálogo** de produtos de supermercado brasileiro (300 a 500 itens) com nome, abreviações típicas de cupom, unidade, faixa de preço e categoria (alimento ou não, útil para o porteiro). Revisado à mão por amostragem e versionado como CSV/JSON pequeno no repo. O código sorteia as notas a partir do catálogo com **semente fixa**. Vantagens: custo quase zero, reprodutível, total sempre bate (calculado por código), e o LLM continua sendo "quem gera o conteúdo".

Pipeline do gerador (funções puras, testáveis, chamadas depois pela DAG 3):
1. `gerar_conteudo(semente)` → JSON: mercado (Faker `pt_BR`, CNPJ falso), data, 3 a 40 itens, quantidades, preços, total, chave de 44 dígitos.
2. `validar(json)` → soma dos itens = total; campos obrigatórios; tipos.
3. `renderizar(json, estilo)` → imagem do cupom NFC-e: largura de ~48 colunas (bobina de 80 mm), fonte monoespaçada, cabeçalho (razão social, CNPJ, endereço), "DOCUMENTO AUXILIAR DA NOTA FISCAL DE CONSUMIDOR ELETRÔNICA", linhas de item no padrão `001 7891234567890 LEITE INT PARM 1L` / `2 UN X 5,49   10,98`, total, forma de pagamento, chave de acesso, QR code decorativo.
4. `degradar(imagem, semente)` → papel térmico desbotado, amassado, sombra, rotação leve, perspectiva, desfoque, ruído, compressão JPEG, fundo (mesa). A biblioteca **Augraphy** é feita para degradar documentos; Albumentations para geometria e ruído.
5. `dividir(ids, semente)` → treino/val/teste por id (80/10/10), sem sobreposição, com manifesto (id, hash da imagem, divisão).
6. Saída no formato que o Donut usa: pasta de imagens + `metadata.jsonl` com `file_name` e `ground_truth` = `{"gt_parse": {...}}`.

Variedade pesa mais que quantidade: várias fontes térmicas, layouts de 2 ou 3 redes, comprimentos de nota, itens pesados, descontos ("DESC"), itens cancelados. Use as notas reais de molde só para copiar o **layout**, nunca o conteúdo.

## Modelo e treino (S1-11, S2-03)
- **D4:** comece do checkpoint `naver-clova-ix/donut-base-finetuned-cord-v2` (já ajustado em cupons) em vez do `donut-base`: tende a convergir mais rápido. Compare no S1-11 se der tempo.
- Tokens: o Donut serializa o JSON em tokens como `<s_itens>...</s_itens>`. Adicione os tokens das chaves novas e um token de tarefa (`<s_nota>`) ao tokenizer e redimensione as embeddings. **Com LoRA, as embeddings dos tokens novos precisam treinar**: use `modules_to_save` (embeddings e `lm_head`) no `LoraConfig`, senão o modelo não aprende os tokens novos.
- LoRA (PEFT): no decoder (mBART) os alvos usuais são `q_proj`, `k_proj`, `v_proj`, `out_proj`; no encoder (Swin) os nomes são `query`, `key`, `value`. Confira os nomes com `model.named_modules()`.
- **D5:** se o LoRA não aprender o formato em 50 notas, teste fine-tuning completo do decoder (cabe numa T4 com fp16, batch pequeno e *gradient checkpointing*) antes de ir para o plano B.
- Resolução: comece pela do checkpoint e reduza se faltar memória. Cupom é alto e estreito; mantenha a proporção (preenchimento, não esticar).
- `max_length` do decoder: dimensione pela nota mais longa do dataset (contar tokens), com folga.
- Colab gratuito cai e tem limite de sessão: salve checkpoint a cada época no Hugging Face Hub ou no Drive e saiba retomar. Kaggle dá cota semanal de GPU mais previsível.
- Reprodutibilidade: fixe sementes; registre versão do dataset, hiperparâmetros, commit do código e métricas num `run.json` publicado junto com os pesos.
- Curva de aprendizado (S2-03): mesmo teste fixo, treinos com 500, 1.000 e 2.000 notas. Se 1.000 → 2.000 quase não melhora, mais dados não ajudam: o ganho está na variedade.

## Avaliação (S2-05)
- **Acerto por campo**: para cada nota, alinhe itens previstos e reais (por posição ou por melhor correspondência de descrição) e compute acerto exato de `descricao` (também uma versão tolerante, por distância de edição normalizada), `quantidade`, `unidade`; acerto de `data` e da `chave_acesso`.
- **Fração de notas 100% corretas**.
- Sintético e real **separados**, sempre. Real com a ressalva de ~20 notas (algumas centenas de itens): indicativo.
- Tempo de inferência no Mac e em CPU (vai para a S2-06).
- O script de avaliação lê o caminho das notas reais de uma variável de ambiente (`NOTAS_REAIS_DIR`), apontando para fora do repo.

## Versionamento (S2-02)
- **D6:** Hugging Face Hub privado: um repo de dataset (`.../despensa-notas-sinteticas`) e um de modelo (`.../despensa-ocr-donut`), versão por tag (`v1`, `v2`). Baixar com `huggingface_hub` no Colab, na API e no CI manual. Token só em variável de ambiente.
- Alternativa: S3 (custa e exige credencial AWS no Colab) ou DVC (mais "de mercado", mais setup). Para o prazo, HF Hub.

## Serviço de inferência (S2-06)
- Primeiro um **mock** que devolve um JSON fixo conforme o contrato, para destravar API e app no mesmo dia.
- Depois: carregar processador + modelo base + adaptador LoRA (ou modelo já mesclado) **uma vez** no start da API; inferência em CPU na nuvem, MPS no Mac.
- Validar a saída com o modelo Pydantic do contrato; se o JSON vier quebrado, devolver erro claro e o texto bruto, nunca 500 genérico.
- Medir tempo por imagem; reduzir resolução ou usar `torch.inference_mode()` se lento.

## Testes que entram no CI
- Gerador: soma bate, campos obrigatórios, determinismo com a mesma semente, divisão sem sobreposição.
- Métricas: casos pequenos feitos à mão (nota perfeita, item faltando, preço errado).
- Serviço: mock responde conforme o contrato. Nada de baixar o modelo na CI de PR.

## Perguntas típicas desta frente
- D2 (descrição impressa ou normalizada) e D3 (catálogo ou LLM por nota)?
- Quantas redes de supermercado imitar no layout? Quais fontes?
- Começar do CORD v2 ou do `donut-base` (D4)?
- Colab ou Kaggle para o treino? Quem dispara e acompanha (Ângelo ou Matheus)?
- Onde as notas reais ficam no disco de cada um e quem anota?
