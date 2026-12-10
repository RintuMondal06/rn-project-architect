import { create } from 'zustand';

import { ApiError } from '@/core/api/ApiError';
import { logger } from '@/core/logging/logger';
import { identifyUser } from '@/core/monitoring/monitoring';
import { secureStorage } from '@/core/storage/secureStorage';

const ACCESS_TOKEN_KEY = 'session.accessToken';
const REFRESH_TOKEN_KEY = 'session.refreshToken';

export type AuthTokens = { accessToken: string; refreshToken?: string | null };

/** `unknown` until the stored token has been checked at startup. */
export type SessionStatus = 'unknown' | 'signedOut' | 'signedIn';

type SessionState = {
  status: SessionStatus;
  /** Changes on every sign-in and sign-out: caches and in-flight work from an older version are stale. */
  version: number;
  /** Never rejects: falls back to signed out. */
  hydrate: () => Promise<void>;
  /** Store tokens obtained by the auth feature (login). This module never calls the backend itself. */
  signIn: (tokens: AuthTokens) => Promise<void>;
  /** Never rejects. */
  signOut: () => Promise<void>;
};

const reason = (error: unknown) => (error instanceof Error ? error.message : 'unknown');

// In-memory copies: requests never wait on the keychain, and a failed keychain write cannot lose fresh tokens.
let tokens: { access: string | null; refresh: string | null } | undefined;
// Bumped by every sign-in/sign-out; a token refresh started in an older session must not save into a newer one.
let sessionEpoch = 0;
let restoring: Promise<void> | undefined;
// Keychain writes run one at a time, in call order.
let writes: Promise<void> = Promise.resolve();

const serially = (write: () => Promise<void>): Promise<void> => {
  writes = writes.then(write, write);
  return writes;
};

const persist = (next: AuthTokens | null): Promise<void> => {
  tokens = { access: next?.accessToken ?? null, refresh: next?.refreshToken ?? null };
  const { access, refresh } = tokens;
  return serially(async () => {
    try {
      await Promise.all([
        access ? secureStorage.setItem(ACCESS_TOKEN_KEY, access) : secureStorage.removeItem(ACCESS_TOKEN_KEY),
        refresh ? secureStorage.setItem(REFRESH_TOKEN_KEY, refresh) : secureStorage.removeItem(REFRESH_TOKEN_KEY),
      ]);
    } catch (error) {
      // The session keeps working from memory; it may not survive an app restart.
      logger.error('Token storage failed', { reason: reason(error) });
    }
  });
};

const restore = async (): Promise<void> => {
  try {
    const [access, refresh] = await Promise.all([
      secureStorage.getItem(ACCESS_TOKEN_KEY),
      secureStorage.getItem(REFRESH_TOKEN_KEY),
    ]);
    // A sign-in that finished while the keychain was being read wins.
    tokens ??= { access, refresh };
  } catch (error) {
    logger.error('Session restore failed', { reason: reason(error) });
    tokens ??= { access: null, refresh: null };
  }
};

const loadedTokens = async () => {
  restoring ??= restore();
  await restoring;
  return tokens ?? { access: null, refresh: null };
};

export const useSessionStore = create<SessionState>()((set) => ({
  status: 'unknown',
  version: 0,
  // The keychain is read once per app run (StrictMode/Fast Refresh may call this again); later calls re-derive the
  // status from memory, which is authoritative after the first read.
  hydrate: async () => {
    restoring ??= restore();
    await restoring;
    set({ status: tokens?.access ? 'signedIn' : 'signedOut' });
  },
  signIn: async (next) => {
    sessionEpoch += 1;
    const version = sessionEpoch;
    await persist(next);
    set({ status: 'signedIn', version });
  },
  signOut: async () => {
    // The session ends at once (UI and in-flight refreshes see it), whatever the keychain does.
    sessionEpoch += 1;
    set({ status: 'signedOut', version: sessionEpoch });
    identifyUser(null);
    await persist(null);
  },
}));

/** Changes on every sign-in and sign-out (see `createApiClient`'s `getSessionVersion`). */
export const getSessionVersion = () => sessionEpoch;

export const useSessionStatus = () => useSessionStore((state) => state.status);

/** Waits for the startup restore, so early requests and refreshes see the stored session. */
export const getAccessToken = async () => (await loadedTokens()).access;

/**
 * Start a token refresh: the current refresh token plus a `saveTokens` bound to this session. If the user signs
 * out (or another user signs in) before the refresh completes, saving rejects with a `cancelled` ApiError instead
 * of reviving or overwriting the session.
 */
export const beginTokenRefresh = async () => {
  const { refresh } = await loadedTokens();
  const epoch = sessionEpoch;
  const saveTokens = async (next: AuthTokens) => {
    if (epoch !== sessionEpoch) throw new ApiError('cancelled', 'The session changed during the token refresh');
    await persist({ accessToken: next.accessToken, refreshToken: next.refreshToken ?? refresh });
  };
  return { refreshToken: refresh, saveTokens };
};
