# VIMA: guia de marca para quem implementa

Este documento é a fonte de verdade da marca dentro do repositório. Vale para todo mundo que mexe na interface.
Os valores exatos estão em `src/app/src/theme/`. Aqui estão as regras de uso.

Referência visual: canvas "VIMA — Identidade visual" (Entrega 01). Tudo aqui ainda é proposta, sujeita à aprovação do grupo.

---

## 1. Essência em uma linha

A VIMA ajuda as pessoas a aproveitar melhor o que já têm em casa, sem transformar a alimentação em controle.

- Nome: VIMA (de "viva mais"). Slogan oficial: **Mais vida no seu dia.**
- Categoria: despensa inteligente para a cozinha do dia a dia. Descritor curto: **Despensa e receitas.**
- Fluxo central: **Comprar → Organizar → Cozinhar.** A nota fiscal é a entrada, a despensa é a memória e a receita é a possibilidade.
- Personalidade: prática, calorosa e discreta. Nunca mandona, infantil, clínica, robótica ou moralizadora.

## 2. Regras de produto que afetam a interface (inegociáveis)

1. **A pessoa decide, a VIMA sugere.** Nenhuma alteração na despensa sem confirmação explícita: leitura da nota, chat e edições passam por uma etapa de confirmação.
2. **Dados extraídos da nota nunca aparecem como definitivos** antes da tela de Validação.
3. **Estimativa é rotulada como estimativa.** Valores nutricionais vindos de modelo levam o selo "Estimado" (cor `info`), com acesso à fonte (TBCA quando houver).
4. **Indicador de baixa confiança** só existe se o backend entregar uma medida confiável. Não invente.
5. **Perfil Prático** não mostra números nutricionais por padrão. **Perfil Nutrição** mostra, com origem e indicação de estimativa. Mesma identidade visual nos dois perfis.
6. **Nada de roadmap como se estivesse pronto:** notificações de validade, lista de compras, controle de gastos, despensa compartilhada, ajuste de porções e substituições não aparecem como disponíveis. Se precisar mostrar, rotule como "Em breve".
7. **"Você tem X de Y ingredientes"** fala de presença, nunca de quantidade suficiente, a menos que o sistema tenha verificado.
8. Sem gamificação, pontuação, metas compulsórias, sequências ou confete.
9. Segurança alimentar: não afirmar que um alimento está seguro; não usar cheiro ou aparência como critério; data estimada não é validade oficial.

## 3. Voz e microcopy

- Português do Brasil, "você", frases curtas, tom de amiga que cozinha bem.
- Pode: "dá pra", "que tal", "o que tem pra hoje?".
- A IA fala em primeira pessoa e admite limites. A IA **não** tem rosto, mascote, robô ou brilho. Os agentes internos (Inventário, Receitas) nunca aparecem para o usuário: ele conversa só com "a VIMA".
- Humor leve só em contexto neutro. Nunca em alergias, segurança alimentar ou erros graves.
- Evitar: fitness, detox, pecado, proibido, culpa, dieta perfeita, foco, alta performance, revolucionário, "inteligência artificial poderosa", disciplina, compensação. Não classificar alimentos como bons ou ruins.
- Sem emoji na interface.

| Contexto | Exemplo |
|---|---|
| Boas-vindas | Mais vida no seu dia, começando pelo que você já tem. |
| Processando | Estou lendo os itens da sua nota. |
| Sucesso | 12 itens adicionados à despensa. |
| Erro | Não consegui ler toda a nota. Você pode tentar outra foto. |
| Item incerto | Não consegui identificar este item da nota. Pode conferir? |
| Pedido de permissão | Posso atualizar a quantidade de arroz na sua despensa? |
| Sugestão | Que tal uma massa com os tomates que você tem? |
| Nutrição | Os valores nutricionais desta receita são estimados. |
| Segurança | Esta receita contém ingredientes que podem não ser compatíveis com suas restrições. Confira os rótulos e os ingredientes antes de preparar. |

Todo estado de sistema (vazio, erro, sem conexão, permissão negada) responde: **o que aconteceu, o que significa e o que posso fazer agora.**

## 4. Cor

Arquivo: `src/app/src/theme/colors.ts`. Em componentes, use **sempre** as cores semânticas de `useTheme().colors`. Nunca escreva hex soltos.

| Token | Claro | Escuro | Uso |
|---|---|---|---|
| `background` | #FAF6EF creme | #1E1A1D berinjela | fundo das telas |
| `surface` | #FFFFFF | #272226 | cartões, sheets |
| `surfaceMuted` | #F2EEE7 | #312C30 | áreas de apoio, placeholders |
| `text` | #2A2622 | #FAF6EF | texto principal |
| `textSecondary` | #6C6863 | #B2ACB0 | metadados, apoio |
| `divider` | #E5E0DA | #3E393D | separadores (decorativo) |
| `border` | #8A8580 | #847E83 | borda de campos e controles (≥ 3:1) |
| `brand` | #D4552B | #F47852 | marca, ilustração, áreas grandes |
| `action` / `onAction` | #B53F15 / branco | #F47852 / #1E1A1D | botão primário |
| `link` | #B53F15 | #F47852 | links e ações de texto |
| `success` / `info` / `warning` / `danger` | fg + bg | fg + bg | estados, sempre com ícone e texto |

Regras:
- **Tomate #D4552B nunca fica atrás de texto pequeno** (4,09:1 com branco não passa no AA). Para botões, use `action` (#B53F15).
- Erro (#9A1C32) é diferente do tomate dos botões. Estado nunca é comunicado só por cor: ícone + texto sempre.
- Mostarda é destaque. Texto sobre mostarda é sempre grafite.
- Fora do território: verde-limão, gradientes azul-roxo de IA, vermelho promocional, glassmorphism.

## 5. Tipografia

Arquivo: `src/app/src/theme/typography.ts`. Use os estilos de `textStyles`; não crie tamanhos novos.

| Estilo | Fonte | Tamanho / entrelinha | Uso |
|---|---|---|---|
| `display` | Fraunces SemiBold | 40/44 | abertura de tela, onboarding |
| `title1` | Fraunces SemiBold | 28/34 | título de tela |
| `title2` | Fraunces Medium | 22/28 | nome de receita, cartão |
| `section` | Inter SemiBold | 17/24 | título de seção |
| `body` | Inter Regular | 16/24 | texto corrido |
| `support` | Inter Regular | 14/20 | apoio, metadados |
| `label` | Inter SemiBold caixa alta | 12/16 | rótulos curtos |
| `button` | Inter SemiBold | 16/20 | botões |
| `receipt` | JetBrains Mono | 13/18 | itens da nota, quantidades |

- Fraunces só em títulos e momentos editoriais. Interface e dados ficam em Inter.
- JetBrains Mono só onde a nota fiscal aparece (captura, validação, quantidades). Uso pontual.
- Mínimo de 12. Suporte ao aumento de texto do sistema: não fixe alturas que cortem texto.
- No React Native, peso = família (`fontFamily`), não `fontWeight`.

## 6. Layout, forma e movimento

Arquivo: `src/app/src/theme/tokens.ts`.

- Espaçamento em múltiplos de 4 (`spacing`). Margem lateral das telas: 24.
- Raios: controles 12, cartões 16, sheets 24, chips em pílula.
- Área de toque mínima de 44. Botões e campos com 48 de altura.
- **Listas claras antes de cartões.** Cartão só para unidade real de conteúdo (receita, item de validação, destaque). Sem cartões aninhados.
- Sombras leves (`elevation.card`). Sem sombras pesadas, sem gradientes genéricos, sem visual de dashboard administrativo.
- Uma ação clara por vez. O essencial primeiro, os detalhes sob demanda.
- Movimento curto e funcional (120 a 320 ms), nunca bloqueante; respeite `AccessibilityInfo.isReduceMotionEnabled`. Assinatura: as linhas da nota se reorganizando em itens durante a leitura. Sem confete.
- Ícones: Feather de `@expo/vector-icons` (lineares, pontas arredondadas), 20 ou 24, cor `text` ou `textSecondary`.

## 7. Logotipo

Arquivos em `src/app/assets/brand/`. O app desenha os SVGs (`src/app/src/ilustracoes/marca.ts`, com `react-native-svg`); os PNGs ficam para materiais fora do app.

| Arquivo | Onde usar |
|---|---|
| `vima-wordmark` | marca principal sobre creme ou branco |
| `vima-wordmark-escuro` | sobre berinjela (tema escuro) |
| `vima-wordmark-creme` | sobre tomate (splash, campanhas) |
| `vima-simbolo` | símbolo em tomate sobre fundos claros |
| `vima-simbolo-grafite` | símbolo grafite com ponto tomate |
| `vima-simbolo-creme` | sobre tomate (ícone do app) |
| `vima-simbolo-escuro` | sobre berinjela |

- O wordmark é um desenho, não uma fonte. Nunca recrie "vima" com `<Text>`.
- Proporções: wordmark 2,76:1 (largura:altura); símbolo 0,93:1. Nunca distorça.
- Área de proteção: o diâmetro do ponto em todos os lados. Mínimo: wordmark com 72 de largura, símbolo com 16 de altura.
- Não mudar cores, não aplicar sombra, contorno ou gradiente, não girar, não colocar o logotipo dentro de cartões decorativos.
- A UnB aparece em materiais acadêmicos, nunca junto do logotipo.

## 8. A nota que vira possibilidade (elemento proprietário)

Borda picotada (zigue-zague), linhas tracejadas, texto mono tabular e o ponto tomate.
- **Usar em:** onboarding, captura e leitura da nota, carregamentos, campanhas.
- **Evitar:** na interface inteira. Despensa e receitas não viram papel térmico.

## 9. Imagem

- Ilustração: formas chapadas e orgânicas, cores da paleta, um brilho por peça. Para onboarding, estados vazios e campanhas. Sem mascote, chapéu de chef, talheres cruzados, robôs ou brilhos de IA.
- Fotografia: comida real e cotidiana, luz natural, vista superior ou aproximada, pequenas imperfeições. Nada clínico, fitness ou de luxo. Enquanto não houver fotos, use um placeholder com `surfaceMuted` e ícone de câmera, nunca imagem de banco genérica.

No app, as ilustrações do canvas estão em `src/app/src/ilustracoes/`: ingredientes avulsos, a nota com ingredientes e a composição da feira. Aparecem no menu, nos estados vazios, no topo das telas e ao lado dos itens da despensa que têm desenho.

## 10. Acessibilidade (checklist de toda tela)

- [ ] Texto com contraste ≥ 4,5:1 (≥ 3:1 a partir de 24 ou 18,66 negrito); componentes ≥ 3:1.
- [ ] Área de toque ≥ 44.
- [ ] `accessibilityLabel` em botões só com ícone; `accessibilityRole` correto.
- [ ] Informação nunca só por cor.
- [ ] Funciona com texto do sistema ampliado.
- [ ] Redução de movimento respeitada.
- [ ] Foco visível (`colors.focus`).

## 11. Escopo da V1

Telas prioritárias: Despensa (inicial), Enviar nota, Validação, Chat, Perfil. Receitas é extensão.
O app abre num **menu da VIMA** (decisão de 07/12/2026). Depois da escolha, aparece a barra **Despensa | Receitas | Nota | Chat | Perfil**, com a aba Nota em destaque; o botão Menu volta ao início. A Validação faz parte do fluxo da nota e não ocupa aba.

Aparência: o app abre no tema claro; o menu e o Perfil permitem escolher escuro ou o do sistema.

## 12. GitHub e documentação

| Onde | Arquivos |
|---|---|
| README | `docs/assets/readme/`: banner claro e escuro, "como funciona" e créditos |
| Site da documentação | `docs/assets/docs/`: capa, arquitetura e fluxo da nota; tema em `docs/stylesheets/vima.css` |
| Prévia social do repositório | `vima-social-preview.png`, enviada nas configurações do GitHub |

Os diagramas descrevem o que o código faz. Mudou um módulo ou um passo do fluxo, mude o diagrama.
