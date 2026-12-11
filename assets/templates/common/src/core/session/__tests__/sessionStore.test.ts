import { secureStorage } from '@/core/storage/secureStorage';

import type * as StorageModule from '@/core/storage/secureStorage';

import { beginTokenRefresh, getAccessToken, useSessionStore } from '../sessionStore';
import type * as SessionModule from '../sessionStore';

/** Fresh module instances stand in for a new app launch (the keychain is read once per run). */
const relaunch = () => {
  let launch: { session: typeof SessionModule; storage: typeof StorageModule.secureStorage } | undefined;
  jest.isolateModules(() => {
    launch = {
      session: jest.requireActual<typeof SessionModule>('../sessionStore'),
      storage: jest.requireMock<typeof StorageModule>('@/core/storage/secureStorage').secureStorage,
    };
  });
  if (!launch) throw new Error('isolateModules did not run');
  return launch;
};

const stored = () =>
  Promise.all([secureStorage.getItem('session.accessToken'), secureStorage.getItem('session.refreshToken')]);

describe('sessionStore', () => {
  beforeEach(() => useSessionStore.getState().signOut());

  it('restores, signs in and signs out using secure storage', async () => {
    const { hydrate, signIn, signOut } = useSessionStore.getState();

    await hydrate();
    expect(useSessionStore.getState().status).toBe('signedOut');

    await signIn({ accessToken: 'token-1', refreshToken: 'refresh-1' });
    expect(useSessionStore.getState().status).toBe('signedIn');
    await expect(getAccessToken()).resolves.toBe('token-1');
    await expect(stored()).resolves.toEqual(['token-1', 'refresh-1']);

    await signOut();
    expect(useSessionStore.getState().status).toBe('signedOut');
    await expect(getAccessToken()).resolves.toBeNull();
    await expect(stored()).resolves.toEqual([null, null]);
  });

  it('restores a stored session at launch, waiting for the read before handing out tokens', async () => {
    const { session, storage } = relaunch();
    await storage.setItem('session.accessToken', 'stored-token');

    const restoring = session.useSessionStore.getState().hydrate();
    await expect(session.getAccessToken()).resolves.toBe('stored-token');
    await restoring;
    expect(session.useSessionStore.getState().status).toBe('signedIn');
  });

  it('reads the keychain once per launch, so a repeated hydrate keeps the in-memory session', async () => {
    await useSessionStore.getState().signIn({ accessToken: 'token-1' });
    jest.mocked(secureStorage.getItem).mockClear();
    await useSessionStore.getState().hydrate();
    expect(secureStorage.getItem).not.toHaveBeenCalled();
    expect(useSessionStore.getState().status).toBe('signedIn');
  });

  it('saves refreshed tokens, keeping the refresh token when the server does not rotate it', async () => {
    await useSessionStore.getState().signIn({ accessToken: 'token-1', refreshToken: 'refresh-1' });
    const { refreshToken, saveTokens } = await beginTokenRefresh();
    expect(refreshToken).toBe('refresh-1');

    await saveTokens({ accessToken: 'token-2' });
    await expect(stored()).resolves.toEqual(['token-2', 'refresh-1']);
  });

  it('discards a refresh that completes after sign-out', async () => {
    await useSessionStore.getState().signIn({ accessToken: 'token-1', refreshToken: 'refresh-1' });
    const { saveTokens } = await beginTokenRefresh();
    await useSessionStore.getState().signOut();

    await expect(saveTokens({ accessToken: 'token-2', refreshToken: 'refresh-2' })).rejects.toMatchObject({
      kind: 'cancelled',
    });
    await expect(stored()).resolves.toEqual([null, null]);
    await useSessionStore.getState().hydrate();
    expect(useSessionStore.getState().status).toBe('signedOut');
  });

  it("never writes a refresh from user A into user B's session", async () => {
    await useSessionStore.getState().signIn({ accessToken: 'a-token', refreshToken: 'a-refresh' });
    const { saveTokens } = await beginTokenRefresh();
    await useSessionStore.getState().signOut();
    await useSessionStore.getState().signIn({ accessToken: 'b-token', refreshToken: 'b-refresh' });

    await expect(saveTokens({ accessToken: 'a-token-2' })).rejects.toMatchObject({ kind: 'cancelled' });
    await expect(stored()).resolves.toEqual(['b-token', 'b-refresh']);
  });

  it('falls back to signed out when secure storage cannot be read at launch', async () => {
    jest.spyOn(console, 'error').mockImplementation(() => undefined);
    const { session, storage } = relaunch();
    jest.mocked(storage.getItem).mockRejectedValueOnce(new Error('keychain locked'));

    await session.useSessionStore.getState().hydrate();
    expect(session.useSessionStore.getState().status).toBe('signedOut');
  });

  it('keeps the session in memory when a keychain write fails', async () => {
    jest.mocked(secureStorage.setItem).mockRejectedValueOnce(new Error('keychain locked'));
    jest.spyOn(console, 'error').mockImplementation(() => undefined);
    await useSessionStore.getState().signIn({ accessToken: 'token-3' });
    expect(useSessionStore.getState().status).toBe('signedIn');
    await expect(getAccessToken()).resolves.toBe('token-3');
  });
});
