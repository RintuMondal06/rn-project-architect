import {
  AxiosError,
  create as createAxiosInstance,
  isAxiosError,
  isCancel,
  type AxiosAdapter,
  type AxiosInstance,
} from 'axios';

import { ApiError } from './ApiError';

declare module 'axios' {
  interface AxiosRequestConfig {
    /** Send without the bearer token (login, refresh, public endpoints). 401s then never trigger a refresh. */
    skipAuth?: boolean;
    /** Internal: set once a request has been retried after a token refresh. */
    _retried?: boolean;
    /** Internal: session version the request was sent in. */
    _session?: number;
  }
}

export type ApiClientConfig = {
  baseURL: string | undefined;
  timeoutMs?: number;
  getAccessToken: () => Promise<string | null>;
  /** Renew the session and resolve the new access token. Reject with an `ApiError`: transient kinds keep the session. */
  refreshAccessToken: () => Promise<string>;
  /** Called when an authenticated request stays unauthorized (refresh refused or retry got 401 again). */
  onSessionExpired: () => void;
  /** Changes on every sign-in/sign-out; a late 401 from an earlier session is dropped, never retried. */
  getSessionVersion?: () => number;
  /** Test seam: replaces the network layer. */
  adapter?: AxiosAdapter;
};

const DEFAULT_TIMEOUT_MS = 15_000;
const REFRESH_REFUSED_STATUSES = new Set([400, 401, 403]);

/** The session is over when the server refused the refresh or it cannot run; offline, timeout and 5xx are not. */
const isRefreshRefused = (error: unknown): boolean => {
  if (!(error instanceof ApiError)) return true; // unexpected: fail safe
  if (error.kind === 'http') return REFRESH_REFUSED_STATUSES.has(error.status ?? 0);
  return error.kind === 'config' || error.kind === 'parse';
};

/** Normalise anything axios throws into the app's single error type. */
export const toApiError = (error: unknown): ApiError => {
  if (error instanceof ApiError) return error;
  if (isCancel(error)) return new ApiError('cancelled', 'Request was cancelled');
  if (!isAxiosError(error)) return new ApiError('network', 'Request failed unexpectedly');
  // Method only: URLs can carry ids, and these messages reach logs and crash reports.
  const label = `${error.config?.method?.toUpperCase() ?? 'REQUEST'} request`;
  if (error.code === AxiosError.ECONNABORTED || error.code === AxiosError.ETIMEDOUT) {
    return new ApiError('timeout', `${label} timed out`);
  }
  if (error.response) {
    return new ApiError('http', `${label} failed with ${error.response.status}`, {
      status: error.response.status,
      data: error.response.data,
    });
  }
  return new ApiError('network', `${label} failed: network error`);
};

/**
 * Transport only: base URL, bearer token, timeout, 401 -> single shared refresh -> one retry,
 * sign-out only when the refresh is refused, error normalisation. Endpoints live in the owning feature (`features/<name>/api/`), never here.
 */
export const createApiClient = ({
  baseURL,
  timeoutMs = DEFAULT_TIMEOUT_MS,
  getAccessToken,
  refreshAccessToken,
  onSessionExpired,
  getSessionVersion = () => 0,
  adapter,
}: ApiClientConfig): AxiosInstance => {
  const client = createAxiosInstance({ baseURL, timeout: timeoutMs, headers: { Accept: 'application/json' }, adapter });

  // Concurrent 401s of one session share one refresh instead of racing the refresh token.
  // Keyed by session: after a sign-out/sign-in, the next user never joins the previous user's refresh.
  let pendingRefresh: { session: number; token: Promise<string> } | null = null;
  const refreshOnce = (): Promise<string> => {
    const session = getSessionVersion();
    if (pendingRefresh?.session === session) return pendingRefresh.token;
    const token = refreshAccessToken().finally(() => {
      if (pendingRefresh?.token === token) pendingRefresh = null;
    });
    pendingRefresh = { session, token };
    return token;
  };

  // A late 401 for a token that has since been replaced retries with the stored token instead of refreshing again.
  const freshAccessToken = async (sentAuthorization: unknown) => {
    const current = await getAccessToken();
    return current && sentAuthorization !== `Bearer ${current}` ? current : refreshOnce();
  };

  // Requests that shared one refused refresh sign out once: the first one ends the session (and bumps its version).
  const expireSession = (session: number | undefined) => {
    if (session === getSessionVersion()) onSessionExpired();
    return new ApiError('session', 'Session expired', { status: 401 });
  };

  client.interceptors.request.use(async (config) => {
    if (!config.baseURL) throw new ApiError('config', 'API base URL is not configured (src/core/config/env.ts)');
    if (!config.skipAuth) {
      config._session = getSessionVersion();
      const token = await getAccessToken();
      if (token) config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  });

  client.interceptors.response.use(undefined, async (error: unknown) => {
    const config = isAxiosError(error) ? error.config : undefined;
    const unauthorized = isAxiosError(error) && error.response?.status === 401;
    // No token was sent (public call, or signed out): a 401 here is not an expired session.
    if (!unauthorized || !config || config.skipAuth || !config.headers.Authorization) throw toApiError(error);

    // Signed out (or another user signed in) while this request was in flight: drop it quietly.
    if (config._session !== getSessionVersion()) throw new ApiError('cancelled', 'The session changed during the request');
    if (config._retried) throw expireSession(config._session);
    let accessToken: string;
    try {
      accessToken = await freshAccessToken(config.headers.Authorization);
    } catch (refreshError) {
      // Signed out (or a new user signed in) during the refresh: that session is already handled.
      if (refreshError instanceof ApiError && refreshError.kind === 'cancelled') throw refreshError;
      if (isRefreshRefused(refreshError)) throw expireSession(config._session);
      throw toApiError(refreshError); // e.g. offline: keep the session, report the transient error
    }
    config._retried = true;
    config.headers.Authorization = `Bearer ${accessToken}`;
    return client.request(config);
  });

  return client;
};
