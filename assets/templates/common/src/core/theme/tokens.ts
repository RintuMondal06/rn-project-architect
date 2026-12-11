import { FONT_WEIGHTS } from './fonts';

/**
 * PROVISIONAL non-colour tokens: structure only, NOT approved values.
 * Replace from the client Figma (variables/styles) and document in DESIGN_SYSTEM.md.
 * Colours live in `palettes.ts`. BRD-only placeholder screens must not use these.
 */
export const tokens = {
  spacing: { xs: 4, sm: 8, md: 16, lg: 24, xl: 32 },
  radius: { sm: 4, md: 8, lg: 16 },
  typography: { size: { sm: 13, md: 16, lg: 18, xl: 24 }, weight: FONT_WEIGHTS },
} as const;

export type Tokens = typeof tokens;
