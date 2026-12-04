# app

App mobile do gestor de despensa.

## Telas previstas
- **Despensa:** itens que há em casa.
- **Enviar nota:** foto da notinha, enviada ao OCR via API.
- **Validação:** o usuário confere e corrige o rascunho lido antes de entrar na despensa.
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
inclui `despensa`, `notas`, `perfil` e `receitas`. A função compartilhada para
separar listas por vírgula fica em `src/features/shared/listas.ts`.

## Identidade visual

O tema usa `#f5a24e` como cor principal, com tons claros para realces e superfícies
neutras para manter a leitura. Textos e ações destrutivas usam cores próprias para
preservar contraste e indicar claramente erros e exclusões. Os botões reutilizáveis
ficam em `src/components/AppButton.tsx`; as cores compartilhadas, em
`src/theme/colors.ts`. A tela inicial destaca Despensa, Notas, Receitas e Perfil
em cartões. Chat continua disponível no menu, junto com Health/OCR agrupados como
ferramentas técnicas.

## Aviso obrigatório na tela
O app apoia a decisão, **não** é aconselhamento nutricional nem garantia de segurança alimentar.

## Como trabalhar sem a API pronta

Use respostas simuladas (mocks) conforme o contrato OpenAPI definido em `src/api`.

## Despensa

O botão `GET /despensa` abre a lista de produtos retornada pela API. Cada produto
pode ser editado (nome, correspondência TBCA, quantidade, unidade e validade) ou excluído após confirmação.
O botão `POST /despensa/itens` abre o formulário de inclusão no mesmo modal; após salvar,
o modal retorna à lista. As ações usam `PATCH /despensa/itens/{item_id}` e
`DELETE /despensa/itens/{item_id}`.

## Receitas

A tela Receitas coleta produtos preferidos, dificuldade, tempo máximo de preparo,
quantidade de pratos, critérios nutricionais livres e outras orientações. Ela
prepara um objeto JSON para o agente, mas ainda não envia o pedido: a integração
com o agente não está conectada nesta tela.

## Perfil

A tela Perfil coleta aversões/alergias e preferências alimentares, separadas por
vírgula, e prepara um objeto JSON. O envio será conectado quando houver um
endpoint de perfil.

## Notas

A tela oferece somente as ações de anexar uma imagem da galeria ou tirar uma foto
com a câmera. A imagem selecionada é enviada como multipart para `POST /notas`.
O Expo Image Picker solicita as permissões de fotos e câmera no iPhone.

## Frente

App (Matheus).

## Regras
- Nenhuma chave de API embutida no app.
- Imagens de notas reais nunca vão para o Git.
