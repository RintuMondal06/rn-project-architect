/**
 * Fonts are linked into the native projects, so they are available at launch: put the files in
 * `src/assets/fonts/` (listed in react-native.config.js), run `npm run fonts:link`, then rebuild the app.
 * Kept as a hook so AppProviders is identical on both runtimes.
 */
export const useAppFonts = (): boolean => true;
