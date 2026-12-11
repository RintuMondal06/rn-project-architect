import { create as createAxiosInstance, type AxiosAdapter } from 'axios';

import type { AuthTokens } from '@/core/session/sessionStore';

import { ApiError } from './ApiError';
import { toApiError } from './httpClient';

type TokenRefreshConfig = {
  baseURL: string | undefined;
  /** Refresh endpoint path from the API contract (env). Unset = refresh always fails -> sign out. */
  refreshPath: string | undefined;
  /** The stored refresh token and a save bound to the current session (see `beginTokenRefresh`). */
  beginRefresh: () => Promise<{ refreshToken: string | null; saveTokens: (tokens: AuthTokens) => Promise<void> }>;
  adapter?: AxiosAdapter;
};

/**
 * Refresh via `POST <refreshPath> { refreshToken }` -> `{ accessToken, refreshToken? }`.
 * Adjust only `parseTokens` and the request body if the API contract differs.
 * Uses a bare axios instance so the refresh call never re-enters the 401 interceptor.
 */
export const createTokenRefresher = ({ baseURL, refreshPath, beginRefresh, adapter }: TokenRefreshConfig) => {
  const refreshClient = createAxiosInstance({ baseURL, timeout: 15_000, adapter });

  const parseTokens = (data: unknown, previousRefreshToken: string): AuthTokens => {
    const body = typeof data === 'object' && data !== null ? data : {};
    const accessToken = 'accessToken' in body ? body.accessToken : undefined;
    const refreshToken = 'refreshToken' in body ? body.refreshToken : undefined;
    if (typeof accessToken !== 'string') throw new ApiError('parse', 'Refresh response has no accessToken');
    return { accessToken, refreshToken: typeof refreshToken === 'string' ? refreshToken : previousRefreshToken };
  };

  return async (): Promise<string> => {
    const { refreshToken, saveTokens } = await beginRefresh();
    if (!baseURL || !refreshPath || !refreshToken) throw new ApiError('config', 'Token refresh is not configured');
    const { data } = await refreshClient.post<unknown>(refreshPath, { refreshToken }).catch((error: unknown) => {
      throw toApiError(error);
    });
    const tokens = parseTokens(data, refreshToken);
    await saveTokens(tokens);
    return tokens.accessToken;
  };
};
