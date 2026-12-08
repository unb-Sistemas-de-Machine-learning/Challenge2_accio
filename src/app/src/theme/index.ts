import { useColorScheme } from 'react-native';
import { darkColors, lightColors, palette, type ThemeColors } from './colors';
import { fontFamily, textStyles, type TextVariant } from './typography';
import { elevation, motion, radii, screenPadding, sizes, spacing } from './tokens';

export { darkColors, elevation, fontFamily, lightColors, motion, palette, radii, screenPadding, sizes, spacing, textStyles };
export type { TextVariant, ThemeColors };
export { useBrandFonts } from './fonts';

export type ColorScheme = 'light' | 'dark';

export function getTheme(scheme: ColorScheme) {
  return {
    scheme,
    colors: scheme === 'dark' ? darkColors : lightColors,
    text: textStyles,
    fontFamily,
    spacing,
    screenPadding,
    radii,
    sizes,
    elevation,
    motion,
  };
}

export type Theme = ReturnType<typeof getTheme>;
export function useTheme(): Theme {
  const scheme = useColorScheme() === 'dark' ? 'dark' : 'light';
  return getTheme(scheme);
}
