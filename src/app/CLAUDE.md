@AGENTS.md

## Marca e interface (VIMA)

Antes de criar ou alterar qualquer tela, componente ou texto da interface, siga o guia de marca:
@../../docs/brand/BRAND.md

Regras rápidas:
- Cores, fontes, espaçamentos, raios e sombras vêm de `src/theme` (`useTheme()`). Nunca escreva hex, `fontSize` ou `fontFamily` soltos em componentes.
- Use os componentes de `src/components` antes de criar outro.
- Tomate #D4552B nunca fica atrás de texto pequeno: botões usam `colors.action`.
- Estados sempre com ícone e texto, nunca só cor.
- Nenhuma alteração na despensa sem confirmação do usuário.
- Estimativas aparecem rotuladas como "Estimado". Perfil Prático não mostra números nutricionais.
- Funcionalidades do roadmap não aparecem como disponíveis.
- Logotipo e ilustrações: SVGs de `src/ilustracoes`. Nunca recrie "vima" com texto.
- Ícones Feather. Sem emoji. Português do Brasil, no tom do guia.
