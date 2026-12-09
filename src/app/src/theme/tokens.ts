import type { ViewStyle } from 'react-native';
export const spacing = {
  none: 0,
  xxs: 4,
  xs: 8,
  sm: 12,
  md: 16,
  lg: 24,
  xl: 32,
  xxl: 48,
  xxxl: 64,
} as const;
export const screenPadding = spacing.lg;

export const radii = {
  xs: 6,
  sm: 10,
  control: 12,
  card: 16,
  sheet: 24,
  pill: 999,
} as const;

export const sizes = {
  touchTarget: 44,
  buttonHeight: 48,
  inputHeight: 48,
  iconSm: 16,
  icon: 20,
  iconLg: 24,
  hairline: 1,
  columnMax: 480,
} as const;
export const elevation = {
  none: {} as ViewStyle,
  card: {
    shadowColor: '#2A2622',
    shadowOpacity: 0.08,
    shadowRadius: 14,
    shadowOffset: { width: 0, height: 6 },
    elevation: 3,
  } as ViewStyle,
  sheet: {
    shadowColor: '#2A2622',
    shadowOpacity: 0.14,
    shadowRadius: 24,
    shadowOffset: { width: 0, height: -4 },
    elevation: 8,
  } as ViewStyle,
};
export const motion = {
  duration: { fast: 120, base: 200, slow: 320 },
  easing: { standard: [0.2, 0, 0, 1] as const, exit: [0.4, 0, 1, 1] as const },
} as const;
