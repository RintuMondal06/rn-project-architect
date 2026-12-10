import { renderHook } from '@testing-library/react-native';
import * as ReactNative from 'react-native';

import { palettes } from '../palettes';
import { makeStyles, resolveScheme, useNavigationTheme, useTheme } from '../useTheme';

describe('theme', () => {
  afterEach(() => jest.restoreAllMocks());

  it('follows the system unless the appearance is pinned', () => {
    expect(resolveScheme('system', 'dark')).toBe('dark');
    expect(resolveScheme('system', null)).toBe('light');
    expect(resolveScheme('light', 'dark')).toBe('light');
    expect(resolveScheme('dark', 'light')).toBe('dark');
  });

  it('switches palettes, navigation theme and styles with the OS scheme', async () => {
    jest.spyOn(ReactNative, 'useColorScheme').mockReturnValue('dark');
    const useStyles = makeStyles(({ colors }) => ({ root: { backgroundColor: colors.surface.default } }));

    const { result } = await renderHook(() => ({ theme: useTheme(), nav: useNavigationTheme(), styles: useStyles() }));

    expect(result.current.theme.colors).toBe(palettes.dark);
    expect(result.current.nav.dark).toBe(true);
    expect(result.current.styles.root.backgroundColor).toBe(palettes.dark.surface.default);
  });
});
