import { renderHook } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { ThemeProvider, useNavigatorTheme } from '../navigationThemeBase';
import { palettes } from '../palettes';
import { NAVIGATION_THEMES } from '../useTheme';

describe('navigation theme', () => {
  it.each(['light', 'dark'] as const)('reaches the navigators in %s mode', async (scheme) => {
    const wrapper = ({ children }: { children: ReactNode }) => (
      <ThemeProvider value={NAVIGATION_THEMES[scheme]}>{children}</ThemeProvider>
    );
    const { result } = await renderHook(() => useNavigatorTheme(), { wrapper });
    expect(result.current.dark).toBe(scheme === 'dark');
    expect(result.current.colors.background).toBe(palettes[scheme].surface.default);
  });
});
