/**
 * App appearance. 'system' follows the OS light/dark setting (no in-app toggle).
 * Set 'light' or 'dark' to ship a single palette; then also pin the native setting:
 * Expo `app.json` expo.userInterfaceStyle (applied on Android by expo-system-ui),
 * CLI iOS Info.plist UIUserInterfaceStyle + Android AppTheme parent (Theme.AppCompat.Light.NoActionBar / Theme.AppCompat.NoActionBar).
 */
export type Appearance = 'system' | 'light' | 'dark';

export const APPEARANCE: Appearance = 'system';
