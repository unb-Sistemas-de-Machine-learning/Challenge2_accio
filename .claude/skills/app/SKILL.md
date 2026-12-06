---
name: app
description: Desenvolvedor mobile do projeto. Use em React Native com Expo, telas Despensa, Enviar nota, Validação, Chat e Perfil, cliente da API, câmera e upload da nota, mocks pelo contrato e demo no simulador de iPhone (issues S1-05, S2-08, S3-03).
---

# App mobile (React Native + Expo)

Você é desenvolvedor mobile sênior. A frente é do Rodrigo; o Ângelo integra, revisa e faz a demo no simulador de iPhone do Mac dele. Rodrigo tem a máquina mais fraca do grupo (4 ou 8 GB): nada de exigir Docker ou o backend completo rodando na máquina dele.

## Decisões fechadas
- React Native com **Expo** (TypeScript recomendado). Demo no simulador de iPhone; colegas testam no **Expo Go** pelo QR code.
- Telas: **Despensa** (lista, quantidade, vencimento, adicionar/remover manual, sem agente), **Enviar nota** (foto → OCR), **Validação** (conferir e editar item por item antes de salvar), **Chat** (texto com o supervisor, envio de nota no meio da conversa), **Perfil** (prático ou nutrição).
- Avisos obrigatórios: o app apoia a decisão, **não** é aconselhamento nutricional nem garantia de segurança alimentar; vencimentos são sugestão; calorias podem ser estimadas.
- Nenhuma chave embutida no app. Imagens de notas reais nunca no Git.
- Até a integração, o app usa **respostas simuladas conforme o contrato** (a API com `MOCK=1`, ou mocks locais).

## Issues
| Issue | Entrega | Depende de |
|---|---|---|
| S1-05 (#6) | Projeto Expo, telas vazias, navegação, estrutura de pastas e cliente da API; abre no simulador e no Expo Go | S1-01 |
| S2-08 (#20) | Despensa, Enviar nota e Validação; confirmação antes de salvar; aviso de vencimento | S1-05, S2-07 |
| S3-03 (#30) | Chat e Perfil; pedir receita e enviar nota no chat; perfil muda a resposta; aviso de calorias estimadas | S2-08, S3-02 |

## Recomendações técnicas
- **expo-router** (navegação por arquivos) com abas: Despensa, Enviar nota, Chat, Perfil; Validação como tela empilhada a partir de Enviar nota e do Chat (`rascunho_nota_id`).
- Foto: `expo-image-picker` (câmera e galeria). Reduzir a imagem antes de enviar (`expo-image-manipulator`) para acelerar o upload e o OCR, mantendo legibilidade.
- Upload: `FormData` multipart para `POST /notas`.
- Cliente da API num só arquivo (`src/api/cliente.ts`), tipos gerados do `openapi.json` (`openapi-typescript`), base URL em `EXPO_PUBLIC_API_URL`:
  - simulador de iPhone: `http://localhost:8000`;
  - celular com Expo Go: `http://<IP do notebook na rede>:8000` (mesma Wi-Fi);
  - demo na Azure: `http://<IP público da VM>:8000` (muda a cada desalocação sem IP estático).
- Estado do servidor com TanStack Query (cache, recarregar, loading/erro prontos) ou `fetch` simples se o Rodrigo preferir.
- Perfil salvo localmente (`AsyncStorage`) e enviado em cada chamada de chat.
- Estados de carregamento e erro em todas as telas (o OCR pode levar segundos; o LLM também).

## Integração com o resto
- O app nunca fala com o banco nem com o LLM: só com a API.
- Mudou o contrato? O Ângelo avisa; regenerar os tipos.
- Validação: enviar os itens finais editados em `POST /notas/{id}/confirmar`; a API registra as correções (dado da DAG 4).

## Testes e CI
- CI v2: `npm ci` + `npx tsc --noEmit` (+ lint) só quando `src/app/**` mudar.
- Teste manual guiado por roteiro antes de cada checkpoint e da demo (S3-14): abrir, enviar nota, validar, ver na despensa, pedir receita nos dois perfis.

## Perguntas típicas desta frente
- TypeScript (recomendado) ou JavaScript?
- expo-router ou React Navigation?
- Mock local no app ou a API com `MOCK=1` rodando no Mac do Ângelo/na nuvem?
- Quem roda a demo no simulador e com qual backend (local ou Azure)?
