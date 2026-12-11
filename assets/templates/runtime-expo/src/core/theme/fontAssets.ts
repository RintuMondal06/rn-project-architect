import type { FontSource } from 'expo-font';

/**
 * Font files loaded at launch, keyed by the family names in `fonts.ts` (FONT_FAMILIES). Empty = system font only.
 *   'Inter-Regular': require('../../assets/fonts/Inter-Regular.ttf'),
 */
export const FONT_ASSETS: Record<string, FontSource> = {};
