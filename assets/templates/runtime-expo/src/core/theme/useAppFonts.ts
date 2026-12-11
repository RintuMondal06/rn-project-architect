import { useFonts } from 'expo-font';
import { useEffect } from 'react';

import { logger } from '@/core/logging/logger';

import { FONT_ASSETS } from './fontAssets';

/**
 * True once the fonts in `fontAssets.ts` are loaded. AppProviders renders the app only after that, so no text
 * flashes in a fallback font. A load failure never blocks launch: it is logged and the system font is used.
 */
export const useAppFonts = (): boolean => {
  const [loaded, error] = useFonts(FONT_ASSETS);
  useEffect(() => {
    if (error) logger.error('font loading failed; using the system font', { error: error.message });
  }, [error]);
  return loaded || error !== null;
};
