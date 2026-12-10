import { useMemo } from 'react';
import { StyleSheet, useColorScheme, type ImageStyle, type TextStyle, type ViewStyle } from 'react-native';

import { APPEARANCE, type Appearance } from './appearance';
import { DarkTheme, DefaultTheme, type NavigationTheme } from './navigationThemeBase';
import { palettes, type ColorScheme, type Palette } from './palettes';
import { tokens } from './tokens';

export type Theme = Readonly<{ scheme: ColorScheme; colors: Palette } & typeof tokens>;

export const resolveScheme = (appearance: Appearance, system: string | null | undefined): ColorScheme => {
  if (appearance !== 'system') return appearance;
  return system === 'dark' ? 'dark' : 'light';
};

// Built once: consumers get stable references, so memoised styles only rebuild on a scheme change.
const THEMES: Record<ColorScheme, Theme> = {
  light: { scheme: 'light', colors: palettes.light, ...tokens },
  dark: { scheme: 'dark', colors: palettes.dark, ...tokens },
};

const toNavigationTheme = (scheme: ColorScheme): NavigationTheme => {
  const base = scheme === 'dark' ? DarkTheme : DefaultTheme;
  const colors = palettes[scheme];
  return {
    ...base,
    colors: {
      ...base.colors,
      primary: colors.action.primary,
      background: colors.surface.default,
      card: colors.surface.default,
      text: colors.text.primary,
      border: colors.border.default,
    },
  };
};

export const NAVIGATION_THEMES: Record<ColorScheme, NavigationTheme> = {
  light: toNavigationTheme('light'),
  dark: toNavigationTheme('dark'),
};

export const useTheme = (): Theme => THEMES[resolveScheme(APPEARANCE, useColorScheme())];

/** Navigation container theme (screen background, headers, tab bar) for the active scheme. */
export const useNavigationTheme = (): NavigationTheme => NAVIGATION_THEMES[useTheme().scheme];

/**
 * Theme-aware styles, recreated only when the scheme changes (memoised per component instance):
 *   const useStyles = makeStyles(({ colors, spacing }) => ({ root: { backgroundColor: colors.surface.default } }));
 *   const styles = useStyles();
 */
type NamedStyles<T> = { [Key in keyof T]: ViewStyle | TextStyle | ImageStyle };

export const makeStyles =
  <T extends NamedStyles<T>>(factory: (theme: Theme) => T) =>
  (): T => {
    const theme = useTheme();
    return useMemo(() => StyleSheet.create(factory(theme)), [theme]);
  };
