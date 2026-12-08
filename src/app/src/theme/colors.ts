export const palette = {
  tomate: {
    50: '#FFF1EB',
    100: '#FFE0D3',
    200: '#FFC3AB',
    300: '#FF9D7C',
    400: '#F47852',
    500: '#D4552B',
    600: '#B53F15',
    700: '#973109',
    800: '#742306',
    900: '#501A09',
  },
  oliva: {
    50: '#F5F8F0',
    100: '#E8EEDE',
    200: '#D2DCC0',
    300: '#B7C49C',
    400: '#99A97A',
    500: '#6B7A4B',
    600: '#525E37',
    700: '#3D4729',
    800: '#2A311D',
    900: '#1F2416',
  },
  mostarda: {
    50: '#FEF6E8',
    100: '#FAE9CD',
    200: '#F3D29E',
    300: '#E3A93B',
    400: '#CD972E',
    500: '#B17B00',
    600: '#936000',
    700: '#7A4E00',
    800: '#5D3A00',
    900: '#402900',
  },
  neutro: {
    50: '#FAF6EF',
    100: '#F2EEE7',
    200: '#E5E0DA',
    300: '#CECAC3',
    400: '#AFAAA4',
    500: '#8A8580',
    600: '#6C6863',
    700: '#504C48',
    800: '#3B3733',
    900: '#2A2622',
  },
  berinjela: {
    300: '#B2ACB0',
    500: '#847E83',
    600: '#3E393D',
    700: '#312C30',
    800: '#272226',
    900: '#1E1A1D',
  },
  branco: '#FFFFFF',
} as const;

type StatusColor = { fg: string; bg: string };

export interface ThemeColors {
  background: string;
  surface: string;
  surfaceMuted: string;
  text: string;
  textSecondary: string;
  textDisabled: string;
  divider: string;
  border: string;
  brand: string;
  action: string;
  actionPressed: string;
  onAction: string;
  link: string;
  focus: string;
  overlay: string;
  highlight: string;
  success: StatusColor;
  info: StatusColor;
  warning: StatusColor;
  danger: StatusColor;
}

export const lightColors: ThemeColors = {
  background: palette.neutro[50],
  surface: palette.branco,
  surfaceMuted: palette.neutro[100],
  text: palette.neutro[900],
  textSecondary: palette.neutro[600],
  textDisabled: palette.neutro[500],
  divider: palette.neutro[200],
  border: palette.neutro[500],
  brand: palette.tomate[500],
  action: palette.tomate[600],
  actionPressed: palette.tomate[700],
  onAction: palette.branco,
  link: palette.tomate[600],
  focus: '#295A7B',
  overlay: 'rgba(42, 38, 34, 0.45)',
  highlight: palette.mostarda[300],
  success: { fg: '#4E5C2E', bg: '#E6EADF' },
  info: { fg: '#295A7B', bg: '#DFE9F1' },
  warning: { fg: palette.mostarda[700], bg: palette.mostarda[100] },
  danger: { fg: '#9A1C32', bg: '#FDE0E0' },
};

export const darkColors: ThemeColors = {
  background: palette.berinjela[900],
  surface: palette.berinjela[800],
  surfaceMuted: palette.berinjela[700],
  text: palette.neutro[50],
  textSecondary: palette.berinjela[300],
  textDisabled: palette.berinjela[500],
  divider: palette.berinjela[600],
  border: palette.berinjela[500],
  brand: palette.tomate[400],
  action: palette.tomate[400],
  actionPressed: palette.tomate[300],
  onAction: palette.berinjela[900],
  link: palette.tomate[400],
  focus: '#79ABCF',
  overlay: 'rgba(0, 0, 0, 0.6)',
  highlight: palette.mostarda[300],
  success: { fg: palette.oliva[300], bg: palette.oliva[800] },
  info: { fg: '#79ABCF', bg: '#1D2A35' },
  warning: { fg: palette.mostarda[300], bg: '#3A2A0A' },
  danger: { fg: '#F8767E', bg: '#3A1A20' },
};
