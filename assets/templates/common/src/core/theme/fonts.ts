import type { TextStyle } from 'react-native';

export type FontWeightName = 'regular' | 'medium' | 'semibold' | 'bold';

/**
 * Custom font family per weight; `undefined` = the platform system font (BRD-only / no font files yet).
 * Each value is the font's PostScript name AND its file name in `src/assets/fonts/` (`Inter-SemiBold.ttf`):
 * iOS looks fonts up by PostScript name, Android by file name, so one name works on both.
 * Registering the files: see `useAppFonts.ts` (runtime-specific).
 */
export const FONT_FAMILIES: Record<FontWeightName, string | undefined> = {
  regular: undefined,
  medium: undefined,
  semibold: undefined,
  bold: undefined,
};

const SYSTEM_WEIGHTS: Record<FontWeightName, NonNullable<TextStyle['fontWeight']>> = {
  regular: '400',
  medium: '500',
  semibold: '600',
  bold: '700',
};

/**
 * Text style for a weight: the custom family when set, else the system font at that weight.
 * Never combine a custom family with `fontWeight`: Android does not pick the weight file from it.
 */
export const fontStyle = (weight: FontWeightName): Pick<TextStyle, 'fontFamily' | 'fontWeight'> => {
  const family = FONT_FAMILIES[weight];
  return family ? { fontFamily: family } : { fontWeight: SYSTEM_WEIGHTS[weight] };
};

/** Theme-ready styles per weight: `makeStyles(({ typography }) => ({ title: { ...typography.weight.semibold } }))`. */
export const FONT_WEIGHTS = {
  regular: fontStyle('regular'),
  medium: fontStyle('medium'),
  semibold: fontStyle('semibold'),
  bold: fontStyle('bold'),
} as const;
