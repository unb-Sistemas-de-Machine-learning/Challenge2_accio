# app

App mobile do gestor de despensa.

## Telas

O app abre num menu da VIMA. Depois da escolha, aparecem as cinco abas:
**Despensa | Receitas | Nota | Chat | Perfil**.

- **Despensa:** lista dos itens, com adicionar, editar e excluir.
- **Receitas:** pedido de receita com filtros.
- **Nota:** foto ou galeria; abre a revisão item a item antes de salvar.
- **Chat:** conversa com a VIMA, com envio de nota no meio da conversa.
- **Perfil:** modo **prático** (sem números) ou **nutrição**, alergias e preferências.

## Ferramentas
- **React Native** com **Expo**.
- TypeScript (recomendado).
- Comunicação com a `src/api` pelo contrato OpenAPI.

## Organização do código

As rotas em `src/app/` compõem a tela com os hooks e componentes da funcionalidade
correspondente em `src/features/`. Hooks guardam estado, validações e chamadas de
API; componentes apresentam os formulários, listas e ações. A separação atual
inclui `autenticacao`, `chat`, `despensa`, `notas`, `perfil` e `receitas`. A função compartilhada para
separar listas por vírgula fica em `src/features/shared/listas.ts`.

## Identidade visual

O app usa a marca VIMA. As regras estão em [`docs/brand/BRAND.md`](../../docs/brand/BRAND.md)
e os valores em `src/theme/` (cores, fontes, espaçamentos). O app abre no tema claro;
o menu e o Perfil permitem escolher escuro ou o do sistema. Os componentes base ficam
em `src/components/` e os desenhos em SVG, em `src/ilustracoes/`. Ícone e splash só aparecem em um build nativo, não no Expo Go.

## Aviso obrigatório na tela
O app apoia a decisão, **não** é aconselhamento nutricional nem garantia de segurança alimentar.

## Como trabalhar sem a API pronta

Use a API com `MOCK=1` conforme o contrato OpenAPI definido em `src/api`. Cadastro,
login e perfil ainda precisam do PostgreSQL porque ficam associados à conta.

## Despensa

A aba Despensa mostra os itens de `GET /despensa` e recarrega ao voltar para ela.
Tocar num item abre a edição; a lixeira pede confirmação antes de excluir. **Adicionar
item** abre o formulário. As ações usam `POST /despensa/itens`,
`PATCH /despensa/itens/{item_id}` e `DELETE /despensa/itens/{item_id}`.

## Receitas

A aba Receitas coleta produtos preferidos, dificuldade, tempo máximo de preparo,
porções, critérios nutricionais livres e outras orientações. Ao
pedir uma receita, envia as informações para `POST /chat` usando o modo,
aversões/alergias e preferências salvos na conta.
Com `MOCK=1`, abre um modal com uma receita de exemplo, ingredientes disponíveis
e faltantes com quantidades, número de porções, tempo e descrição. Os botões do
modal exibem o modo de preparo com medidas e valores nutricionais estimados por
porção. Sem o mock, a API precisa de `AGENTES_LIGADOS=1` para responder pelos
agentes; sem essa variável o endpoint retorna `501`.

## Chat

A tela Chat envia o texto para `POST /chat` com o modo, as aversões/alergias e as
preferências salvos na conta, e reaproveita o `conversa_id` para os próximos
turnos. As receitas citadas viram cartões que abrem o mesmo modal da tela
Receitas. Os ícones de câmera e de galeria mandam a imagem no próprio
`POST /chat`: o agente de Inventário lê a nota, responde na conversa e o app abre a
mesma revisão da Despensa. Na revisão, o que não parece alimento começa de fora,
com a opção **Incluir**. A conversa fica só na memória: ao fechar o app, ela se perde.

No modo **prático**, os cartões e o modal não mostram calorias nem nutrientes. No
modo **nutrição**, mostram, junto do aviso de que são estimativas, em parte feitas
por IA, e podem errar.

## Perfil

A tela Perfil salva modo prático/nutrição, aversões/alergias e preferências na
API. O e-mail da conta aparece nessa tela, que também permite encerrar a sessão.

## Contas

As telas de login e cadastro usam `POST /auth/login` e `POST /auth/cadastro`.
O token de acesso de uma hora é persistido com `expo-secure-store`, validado em
`GET /auth/me` ao abrir o app e enviado no cabeçalho Bearer das chamadas privadas.
O Expo Router protege as cinco abas; ao expirar
a sessão, o app retorna para o login.

## Notas fiscais

A aba Nota envia a imagem da câmera ou da galeria como multipart para `POST /notas`.
Quando a API devolve um rascunho, abre a revisão: itens completos já vêm aceitos, o
que falta precisa ser preenchido e o que não parece alimento começa de fora.
**Adicionar à despensa** envia a lista para `POST /notas/{nota_id}/confirmar`;
**Cancelar** descarta o rascunho.

## Rodar no celular com Expo Go

Celular e computador precisam estar na mesma rede. Descubra o IP do computador (no
Mac, `ipconfig getifaddr en0`). Suba a API com `--host 0.0.0.0` (ela fica visível
para a rede local, então não faça isso em Wi-Fi pública) e, em `src/app`:

```bash
npm ci
EXPO_PUBLIC_API_URL=http://<IP do computador>:8001 npx expo start
```

Leia o QR code com a câmera (iPhone) ou com o Expo Go (Android). O Expo Go precisa
estar na versão que aceita o SDK 58.

## Rodar na web

`npm run web` para desenvolver; `EXPO_PUBLIC_API_URL=/api npx expo export --platform web`
para gerar o site. Detalhes em [docs/app.md](../../docs/app.md).

## Frente

App (Rodrigo).

## Regras
- Nenhuma chave de API embutida no app.
- Imagens de notas reais nunca vão para o Git.
