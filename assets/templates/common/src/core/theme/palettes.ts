/**
 * PROVISIONAL semantic colour roles for light and dark: NOT approved brand values.
 * Components use roles (`colors.text.primary`), never raw hex. Replace values from Figma variables.
 */
export type ColorScheme = 'light' | 'dark';

export type Palette = {
  text: { primary: string; secondary: string; inverse: string };
  surface: { default: string; raised: string };
  border: { default: string };
  action: { primary: string; onPrimary: string };
  status: { error: string; success: string; warning: string };
};

export const palettes: Record<ColorScheme, Palette> = {
  light: {
    text: { primary: '#111111', secondary: '#555555', inverse: '#FFFFFF' },
    surface: { default: '#FFFFFF', raised: '#F5F5F5' },
    border: { default: '#D0D0D0' },
    action: { primary: '#111111', onPrimary: '#FFFFFF' },
    status: { error: '#B3261E', success: '#1E7D32', warning: '#8A5A00' },
  },
  dark: {
    text: { primary: '#F2F2F2', secondary: '#A8A8A8', inverse: '#111111' },
    surface: { default: '#121212', raised: '#1E1E1E' },
    border: { default: '#3A3A3A' },
    action: { primary: '#F2F2F2', onPrimary: '#111111' },
    status: { error: '#F2B8B5', success: '#81C995', warning: '#F6C26B' },
  },
};
