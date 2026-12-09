import type { TextStyle } from 'react-native';

export const fontFamily = {
  display: 'Fraunces_600SemiBold',
  displayMedium: 'Fraunces_500Medium',
  body: 'Inter_400Regular',
  bodyMedium: 'Inter_500Medium',
  bodySemiBold: 'Inter_600SemiBold',
  bodyBold: 'Inter_700Bold',
  mono: 'JetBrainsMono_400Regular',
  monoBold: 'JetBrainsMono_700Bold',
} as const;

export const textStyles = {
  display: { fontFamily: fontFamily.display, fontSize: 40, lineHeight: 44, letterSpacing: -0.6 },
  title1: { fontFamily: fontFamily.display, fontSize: 28, lineHeight: 34, letterSpacing: -0.2 },
  title2: { fontFamily: fontFamily.displayMedium, fontSize: 22, lineHeight: 28 },
  section: { fontFamily: fontFamily.bodySemiBold, fontSize: 17, lineHeight: 24 },
  body: { fontFamily: fontFamily.body, fontSize: 16, lineHeight: 24 },
  bodyStrong: { fontFamily: fontFamily.bodySemiBold, fontSize: 16, lineHeight: 24 },
  support: { fontFamily: fontFamily.body, fontSize: 14, lineHeight: 20 },
  label: {
    fontFamily: fontFamily.bodySemiBold,
    fontSize: 12,
    lineHeight: 16,
    letterSpacing: 0.5,
    textTransform: 'uppercase',
  },
  button: { fontFamily: fontFamily.bodySemiBold, fontSize: 16, lineHeight: 20 },
  receipt: { fontFamily: fontFamily.mono, fontSize: 13, lineHeight: 18 },
} satisfies Record<string, TextStyle>;

export type TextVariant = keyof typeof textStyles;
