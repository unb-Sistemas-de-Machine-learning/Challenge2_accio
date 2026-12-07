# App mobile: Chat e Perfil (S3-03)

## O que é

O app (React Native com Expo) só fala com a API. Ele não acessa o banco nem o modelo
de linguagem, e não guarda nenhuma chave. O Chat é a porta de entrada dos agentes: o
usuário escreve o que quer, o supervisor decide qual especialista atende, e a
resposta volta com o texto e as receitas citadas.

## Como funciona

1. Antes de cada mensagem, o app lê o perfil salvo (`GET /perfil`). Assim, trocar de
   modo vale já na mensagem seguinte.
2. A mensagem vai para `POST /chat` com o modo (`pratico` ou `nutricao`) e o
   `conversa_id` do turno anterior.
3. As alergias e preferências da conta vão anexadas em **todas** as mensagens. A
   memória da conversa fica no processo da API; se ele reiniciar, a restrição
   alimentar não se perde.
4. A foto da nota usa o mesmo caminho da Despensa (`POST /notas`, revisão item a
   item e confirmação). Nada entra na despensa sem o usuário confirmar.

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

## Decisões e motivos

- **Envio da nota por `POST /notas`, não dentro do `/chat`:** a leitura de imagem fica
  num lugar só, e a revisão humana é a mesma nas duas telas.
- **Uma resposta por vez, sem streaming:** mais simples; o app mostra o indicador de
  espera.

## Limitações

- A conversa não é salva no celular; sair do app apaga o histórico da tela.
- A nota enviada pelo chat não passa pelo agente de Inventário (o porteiro é a
  S3-01); a confirmação aparece na tela, mas não entra no histórico da conversa.
- Calorias e nutrientes são estimativas, em parte feitas por IA, e podem errar. O app
  apoia a decisão; não é aconselhamento nutricional nem garantia de segurança
  alimentar.
- Teste da interface é manual; a CI confere os tipos e o lint do app.
