# app

App mobile do gestor de despensa.

## Telas previstas
- **Despensa:** dois cartões para exibir o armazém e adicionar produtos manualmente ou por foto de nota fiscal (câmera ou galeria).
- **Revisão da nota:** modal na Despensa para conferir os itens lidos antes de adicioná-los ao armazém.
- **Chat:** conversa com os agentes de receitas.
- **Perfil:** escolha entre **prático** (tempo e ingredientes, esconde números) e **nutrição** (mostra e filtra por calorias, gordura e açúcar).

## Ferramentas
- **React Native** com **Expo**.
- TypeScript (recomendado).
- Comunicação com a `src/api` pelo contrato OpenAPI.

## Organização do código

As rotas em `src/app/` compõem a tela com os hooks e componentes da funcionalidade
correspondente em `src/features/`. Hooks guardam estado, validações e chamadas de
API; componentes apresentam os formulários, listas e ações. A separação atual
inclui `autenticacao`, `despensa`, `notas`, `perfil` e `receitas`. A função compartilhada para
separar listas por vírgula fica em `src/features/shared/listas.ts`.

## Identidade visual

O tema usa `#f5a24e` como cor principal, com tons claros para realces e superfícies
neutras para manter a leitura. Textos e ações destrutivas usam cores próprias para
preservar contraste e indicar claramente erros e exclusões. Os botões reutilizáveis
ficam em `src/components/AppButton.tsx`; as cores compartilhadas, em
`src/theme/colors.ts`. A tela inicial destaca Despensa, Receitas e Perfil em cartões. O envio de notas
fica dentro do cartão Adicionar da Despensa. Chat continua disponível no menu,
junto com Health/OCR agrupados como ferramentas técnicas.

## Aviso obrigatório na tela
O app apoia a decisão, **não** é aconselhamento nutricional nem garantia de segurança alimentar.

## Como trabalhar sem a API pronta

Use a API com `MOCK=1` conforme o contrato OpenAPI definido em `src/api`. Cadastro,
login e perfil ainda precisam do PostgreSQL porque ficam associados à conta.

## Despensa

O cartão **Exibir armazém** abre a lista de produtos retornada pela API. Cada
produto pode ser editado (nome, correspondência TBCA, quantidade, unidade e
validade) ou excluído após confirmação. No cartão **Adicionar**, o botão
**Adicionar manualmente** abre o formulário; as opções de galeria e câmera
enviam a nota fiscal para `POST /notas`. Quando a API retorna um rascunho, a
Despensa abre um modal de revisão: produtos completos já estão aceitos e podem
ser removidos; campos de nome ou quantidade ausentes precisam ser preenchidos
antes de concluir. **Concluir** envia a lista final para
`POST /notas/{nota_id}/confirmar`, que só então inclui os produtos na despensa.
**Cancelar** descarta o rascunho pela API. As ações manuais usam
`POST /despensa/itens`, `PATCH /despensa/itens/{item_id}` e
`DELETE /despensa/itens/{item_id}`.

## Receitas

A tela Receitas coleta produtos preferidos, dificuldade, tempo máximo de preparo,
quantidade de pratos, critérios nutricionais livres e outras orientações. Ao
pedir uma receita, envia as informações para `POST /chat` usando o modo,
aversões/alergias e preferências salvos na conta.
Com `MOCK=1`, abre um modal com uma receita de exemplo, ingredientes disponíveis
e faltantes com quantidades, número de porções, tempo e descrição. Os botões do
modal exibem o modo de preparo com medidas e valores nutricionais estimados por
porção. Sem o mock, o endpoint ainda retorna `501` até a integração com os agentes.

## Perfil

A tela Perfil salva modo prático/nutrição, aversões/alergias e preferências na
API. O e-mail da conta aparece nessa tela, que também permite encerrar a sessão.

## Contas

As telas de login e cadastro usam `POST /auth/login` e `POST /auth/cadastro`.
O token de acesso de uma hora é persistido com `expo-secure-store`, validado em
`GET /auth/me` ao abrir o app e enviado no cabeçalho Bearer das chamadas privadas.
O Expo Router protege as telas de despensa, notas, receitas e perfil; ao expirar
a sessão, o app retorna para o login.

## Notas fiscais

O envio da nota fiscal fica no cartão **Adicionar** da tela Despensa. O usuário
pode escolher uma imagem da galeria ou tirar uma foto com a câmera; ambas são
enviadas como multipart para `POST /notas`. O Expo Image Picker solicita as
permissões de fotos e câmera no iPhone. A antiga rota `/notas` redireciona à
Despensa.

## Frente

App (Matheus).

## Regras
- Nenhuma chave de API embutida no app.
- Imagens de notas reais nunca vão para o Git.
