# App mobile

## Identidade visual (VIMA)

O app segue a marca **VIMA** ("Mais vida no seu dia"), descrita em
[`brand/BRAND.md`](brand/BRAND.md). Cores, fontes, espaçamentos e raios são tokens em
`src/app/src/theme/`; as telas não escrevem esses valores à mão, então mudar a marca é
mudar um lugar só.

- O app abre num menu; depois, cinco abas (Despensa, Receitas, Nota, Chat, Perfil),
  com a Nota em destaque por ser a entrada do fluxo comprar, organizar, cozinhar.
- Tema claro por padrão, com opção de escuro ou o do sistema, salva no aparelho.
- Ilustrações em SVG dos ingredientes do dia a dia, para o app ter cara de cozinha
  de casa. Na despensa, o desenho é escolhido pelo nome do item; sem desenho, vai um
  ícone de pacote.
- Estados sempre com ícone e texto; áreas de toque de 44 pontos; redução de
  movimento respeitada.
- Valores nutricionais levam o selo "Estimado" e citam a base (TACO).
- Fontes: Fraunces nos títulos, Inter na interface e JetBrains Mono nos itens da nota.

Limitações: o guia e o logotipo são a primeira proposta; ícone e splash só aparecem
em um build nativo; a interface ainda não passou por teste com usuários.

## Versão web

O mesmo código gera o site, para que qualquer pessoa teste por um link, no celular ou
no computador, sem instalar nada. Instalar o app no iPhone de terceiros exigiria a
conta paga de desenvolvedor da Apple.

```bash
cd src/app && EXPO_PUBLIC_API_URL=/api npx expo export --platform web
```

O site sai em `dist/` e chama a API em `/api`, no mesmo endereço.

Diferenças em relação ao celular:

- O token de acesso fica no `localStorage` do navegador. No celular fica no cofre do
  aparelho (`expo-secure-store`), que não existe na web.
- Em telas largas, o conteúdo fica numa coluna central.
- A aba Nota oferece uma nota sintética de exemplo, lida com um clique.

Limitação: o `localStorage` pode ser lido por qualquer script da própria página, então
é menos protegido que o cofre do celular.

## Chat e Perfil (S3-03)

## O que é

O app (React Native com Expo) só fala com a API. Ele não acessa o banco nem o modelo
de linguagem, e não guarda nenhuma chave. O Chat é a porta de entrada dos agentes: o
usuário escreve o que quer, o supervisor decide qual especialista atende, e a
resposta volta com o texto e as receitas citadas.

## Como funciona

1. Ao abrir o Chat, o app chama `GET /chat/historico` e restaura a conversa única
   daquela conta, incluindo as receitas citadas.
2. Antes de cada mensagem, o app lê o perfil salvo (`GET /perfil`). Assim, trocar de
   modo vale já na mensagem seguinte.
3. A mensagem vai para `POST /chat` com o modo (`pratico` ou `nutricao`) e o
   `conversa_id` retornado pelo histórico. A API grava o turno no PostgreSQL,
   associado ao usuário autenticado.
   Consultas disparadas pela tela Receitas usam o mesmo agente, mas são pontuais e
   não aparecem no histórico do Chat.
4. As alergias e preferências da conta vão anexadas em **todas** as mensagens.
   O contexto interno do agente continua em memória durante a execução da API, mas
   o histórico salvo não é reenviado ao modelo. Após reiniciar a API, as mensagens
   continuam visíveis, mas o agente não se lembra das conversas anteriores.
5. A foto da nota enviada no chat vai no próprio `POST /chat`: o agente de Inventário
   a lê, responde na conversa e o app abre a revisão item a item. A aba Nota
   continua enviando por `POST /notas`; as duas usam os mesmos serviços e a mesma
   revisão, onde o que não parece alimento começa de fora. Nada entra na despensa
   sem o usuário confirmar. A imagem não é guardada no histórico; fica apenas o
   rótulo textual “Foto da nota”.

## O que muda com o perfil

| | Prático | Nutrição |
|---|---|---|
| Texto da resposta | sem números nutricionais | com calorias e filtros |
| Cartão da receita | tempo e porções | tempo, porções e kcal |
| Detalhe da receita | modo de preparo | modo de preparo e valores nutricionais |
| Aviso de estimativa | não se aplica | na conversa e no detalhe |

Exemplo rodado contra a API real: no modo nutrição, o pedido "até 500 calorias"
devolveu receitas de 177, 464 e 450 kcal por porção; no modo prático, o texto não
trouxe números.

## Preparar receitas e histórico

No resultado da busca, **FAZER** registra a receita e abre a tela de preparo com os
ingredientes, as etapas e, no perfil Nutrição, os valores exibidos. O registro fica
associado à conta; a tela **Últimas receitas** mostra as sete utilizações mais
recentes, inclusive após sair e entrar novamente. Abrir uma receita pelo histórico
não cria outra utilização.

A tela de preparo oferece **REMOVER INGREDIENTES DA DESPENSA** como ação separada.
Antes de qualquer alteração, o app mostra uma prévia e pede confirmação. Ingredientes
cujo nome, unidade ou quantidade não possam ser associados com segurança são
mantidos no estoque e listados como ignorados. Repetir a confirmação da mesma
utilização não aplica o desconto outra vez.

## Decisões e motivos

- **No chat, a foto passa pelo agente** (S3-01): a leitura de nota é uma ferramenta do
  Inventário, e a revisão humana é a mesma nas duas telas.
- **Uma resposta por vez, sem streaming:** mais simples; o app mostra o indicador de
  espera.

## Limitações

- O histórico de texto é persistido por conta no PostgreSQL e reaparece ao abrir
  o Chat. Há uma conversa contínua por usuário, sem seletor de conversas, limitada
  às 20 mensagens mais recentes (10 do usuário e 10 respostas).
- O contexto do agente não é persistido: após reiniciar a API, o transcript aparece,
  mas as mensagens antigas não são incluídas no contexto do modelo. Durante uma
  execução da API, o `MemorySaver` continua acumulando contexto como antes.
- Fotos de notas não são armazenadas no histórico.
- A confirmação da nota aparece na tela, mas não entra no histórico da conversa.
- Calorias e nutrientes são estimativas, em parte feitas por IA, e podem errar. O app
  apoia a decisão; não é aconselhamento nutricional nem garantia de segurança
  alimentar.
- Teste da interface é manual; a CI confere os tipos e o lint do app.
