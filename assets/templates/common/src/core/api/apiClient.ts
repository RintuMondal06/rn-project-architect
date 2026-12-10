import { env } from '@/core/config/env';
import { beginTokenRefresh, getAccessToken, getSessionVersion, useSessionStore } from '@/core/session/sessionStore';

import { createApiClient } from './httpClient';
import { createTokenRefresher } from './tokenRefresh';

/**
 * The app's single HTTP client (axios). Feature API modules import this; screens never call it directly.
 *   const { data } = await apiClient.get<Store[]>('/stores');
 */
export const apiClient = createApiClient({
  baseURL: env.apiUrl,
  getAccessToken,
  refreshAccessToken: createTokenRefresher({
    baseURL: env.apiUrl,
    refreshPath: env.authRefreshPath,
    beginRefresh: beginTokenRefresh,
  }),
  onSessionExpired: () => useSessionStore.getState().signOut(),
  getSessionVersion,
});
