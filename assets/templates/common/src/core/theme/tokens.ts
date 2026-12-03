/**
 * PROVISIONAL tokens: structure only, NOT approved brand values.
 * Replace from the client Figma (variables/styles) and document in DESIGN_SYSTEM.md.
 * BRD-only placeholder screens must not use these.
 */
export const tokens = {
  color: {
    text: { primary: '#000000', inverse: '#FFFFFF' },
    surface: { default: '#FFFFFF' },
    border: { default: '#CCCCCC' },
    action: { primary: '#000000' },
  },
  spacing: { xs: 4, sm: 8, md: 16, lg: 24, xl: 32 },
  radius: { sm: 4, md: 8, lg: 16 },
} as const;

export type Tokens = typeof tokens;
