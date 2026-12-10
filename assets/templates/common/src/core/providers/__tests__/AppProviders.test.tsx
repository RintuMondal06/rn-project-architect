import { useQueryClient, type QueryClient } from '@tanstack/react-query';
import { act, render } from '@testing-library/react-native';

import { useSessionStore } from '@/core/session/sessionStore';

import { AppProviders } from '../AppProviders';

describe('AppProviders', () => {
  it('drops cached server data when the user signs out', async () => {
    await useSessionStore.getState().signIn({ accessToken: 'token-1' });
    let client: QueryClient | undefined;
    const CaptureClient = () => {
      client = useQueryClient();
      return null;
    };
    await render(
      <AppProviders>
        <CaptureClient />
      </AppProviders>,
    );
    act(() => client?.setQueryData(['profile'], { name: 'Sample' }));

    await act(() => useSessionStore.getState().signOut());
    expect(client?.getQueryData(['profile'])).toBeUndefined();
  });
});
