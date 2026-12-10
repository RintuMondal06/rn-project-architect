import { ApiError, getErrorMessage } from '../ApiError';
import { createApiClient } from '../httpClient';
import { shouldRetry } from '../queryClient';

import { fakeServer, type Reply } from '../testing/fakeServer';

const setup = (replies: Reply[], overrides: Partial<Parameters<typeof createApiClient>[0]> = {}) => {
  const server = fakeServer(...replies);
  let token = 'token-1';
  const refreshAccessToken = jest.fn(async () => {
    token = 'token-2';
    return token;
  });
  const onSessionExpired = jest.fn();
  const client = createApiClient({
    baseURL: 'https://api.test/v1',
    getAccessToken: async () => token,
    refreshAccessToken,
    onSessionExpired,
    adapter: server.adapter,
    ...overrides,
  });
  return { client, server, refreshAccessToken, onSessionExpired };
};

describe('apiClient (axios)', () => {
  it('sends the bearer token unless skipAuth is set', async () => {
    const { client, server } = setup([{ status: 200, data: { id: 1 } }, { status: 200 }]);

    const { data } = await client.get<{ id: number }>('/stores', { params: { page: 2 } });
    await client.post('/login', { user: 'a' }, { skipAuth: true });

    expect(data).toEqual({ id: 1 });
    expect(server.requests[0].headers.Authorization).toBe('Bearer token-1');
    expect(server.requests[1].headers.Authorization).toBeUndefined();
  });

  it('refreshes once on 401 and retries with the new token', async () => {
    const { client, server, refreshAccessToken } = setup([{ status: 401 }, { status: 200, data: 'ok' }]);

    await expect(client.get('/me')).resolves.toMatchObject({ data: 'ok' });
    expect(refreshAccessToken).toHaveBeenCalledTimes(1);
    expect(server.requests[1].headers.Authorization).toBe('Bearer token-2');
  });

  it('shares one refresh between concurrent 401s', async () => {
    const { client, refreshAccessToken } = setup([{ status: 401 }, { status: 401 }, { status: 200 }, { status: 200 }]);

    await Promise.all([client.get('/a'), client.get('/b')]);
    expect(refreshAccessToken).toHaveBeenCalledTimes(1);
  });

  it.each([
    ['refused (401)', new ApiError('http', '', { status: 401 })],
    ['not configured', new ApiError('config', '')],
    ['an unknown failure', new Error('boom')],
  ])('ends the session when the refresh is %s', async (_case, failure) => {
    const refreshAccessToken = jest.fn(async (): Promise<string> => {
      throw failure;
    });
    const { client, onSessionExpired } = setup([{ status: 401 }], { refreshAccessToken });

    await expect(client.get('/me')).rejects.toMatchObject({ kind: 'session', status: 401 });
    expect(onSessionExpired).toHaveBeenCalledTimes(1);
  });

  it('signs out once when concurrent requests share a refused refresh', async () => {
    let version = 1;
    const refreshAccessToken = jest.fn(async (): Promise<string> => {
      throw new ApiError('http', '', { status: 401 });
    });
    const onSessionExpired = jest.fn(() => {
      version += 1; // signOut ends the session synchronously
    });
    const { client } = setup([{ status: 401 }, { status: 401 }, { status: 401 }], {
      getSessionVersion: () => version,
      refreshAccessToken,
      onSessionExpired,
    });

    const results = await Promise.allSettled([client.get('/a'), client.get('/b'), client.get('/c')]);
    expect(results.map((result) => result.status)).toEqual(['rejected', 'rejected', 'rejected']);
    expect(refreshAccessToken).toHaveBeenCalledTimes(1);
    expect(onSessionExpired).toHaveBeenCalledTimes(1);
  });

  it.each([
    ['offline', new ApiError('network', '')],
    ['timed out', new ApiError('timeout', '')],
    ['a server error', new ApiError('http', '', { status: 503 })],
  ])('keeps the session when the refresh is %s', async (_case, failure) => {
    const refreshAccessToken = jest.fn(async (): Promise<string> => {
      throw failure;
    });
    const { client, onSessionExpired } = setup([{ status: 401 }], { refreshAccessToken });

    await expect(client.get('/me')).rejects.toBe(failure);
    expect(onSessionExpired).not.toHaveBeenCalled();
  });

  it('retries a late 401 with the already refreshed token instead of refreshing again', async () => {
    const tokens = ['token-1', 'token-2'];
    const { client, server, refreshAccessToken } = setup([{ status: 401 }, { status: 200 }], {
      getAccessToken: async () => tokens.shift() ?? 'token-2',
    });

    await client.get('/me');
    expect(refreshAccessToken).not.toHaveBeenCalled();
    expect(server.requests[1].headers.Authorization).toBe('Bearer token-2');
  });

  it('ends the session when the retried request is still unauthorized', async () => {
    const { client, onSessionExpired, refreshAccessToken } = setup([{ status: 401 }, { status: 401 }]);

    await expect(client.get('/me')).rejects.toMatchObject({ kind: 'session', status: 401 });
    expect(refreshAccessToken).toHaveBeenCalledTimes(1);
    expect(onSessionExpired).toHaveBeenCalledTimes(1);
  });

  it('treats a 401 without a sent token as a plain error, not an expired session', async () => {
    const { client, refreshAccessToken, onSessionExpired } = setup([{ status: 401 }], { getAccessToken: async () => null });

    await expect(client.get('/public')).rejects.toMatchObject({ kind: 'http', status: 401 });
    expect(refreshAccessToken).not.toHaveBeenCalled();
    expect(onSessionExpired).not.toHaveBeenCalled();
  });

  it('does not sign out again when the session changed during the refresh', async () => {
    const changed = new ApiError('cancelled', 'The session changed during the token refresh');
    const refreshAccessToken = jest.fn(async (): Promise<string> => {
      throw changed;
    });
    const { client, onSessionExpired } = setup([{ status: 401 }], { refreshAccessToken });

    await expect(client.get('/me')).rejects.toBe(changed);
    expect(onSessionExpired).not.toHaveBeenCalled();
  });

  it('drops a late 401 from an earlier session instead of retrying it with the new user', async () => {
    let version = 1;
    const { client, refreshAccessToken, onSessionExpired } = setup([{ status: 401 }], {
      getSessionVersion: () => version,
      getAccessToken: async () => {
        version = 2; // the user signs out (another may sign in) while this request is in flight
        return 'token-1';
      },
    });

    await expect(client.get('/orders')).rejects.toMatchObject({ kind: 'cancelled' });
    expect(refreshAccessToken).not.toHaveBeenCalled();
    expect(onSessionExpired).not.toHaveBeenCalled();
  });

  it("never lets the next user's 401 join the previous user's refresh", async () => {
    let version = 1;
    let token = 'a-token';
    let failUserARefresh: (error: ApiError) => void = () => undefined;
    let userARefreshStarted: () => void = () => undefined;
    const refreshStarted = new Promise<void>((resolve) => {
      userARefreshStarted = resolve;
    });
    const refreshAccessToken = jest.fn(() => {
      if (refreshAccessToken.mock.calls.length === 1) {
        userARefreshStarted();
        return new Promise<string>((_, reject) => {
          failUserARefresh = reject;
        });
      }
      token = 'b-token-2';
      return Promise.resolve(token);
    });
    const { client, server } = setup([{ status: 401 }, { status: 401 }, { status: 200, data: 'b' }], {
      getSessionVersion: () => version,
      getAccessToken: async () => token,
      refreshAccessToken,
    });

    const userARequest = client.get('/a');
    await refreshStarted;
    version = 2; // A signs out, B signs in while A's refresh is still running
    token = 'b-token-1';

    await expect(client.get('/b')).resolves.toMatchObject({ data: 'b' });
    expect(refreshAccessToken).toHaveBeenCalledTimes(2);
    expect(server.requests[2].headers.Authorization).toBe('Bearer b-token-2');

    failUserARefresh(new ApiError('cancelled', 'The session changed during the token refresh'));
    await expect(userARequest).rejects.toMatchObject({ kind: 'cancelled' });
  });

  it('never refreshes for unauthenticated requests (e.g. wrong password)', async () => {
    const { client, refreshAccessToken, onSessionExpired } = setup([{ status: 401 }]);

    await expect(client.post('/login', {}, { skipAuth: true })).rejects.toMatchObject({ kind: 'http', status: 401 });
    expect(refreshAccessToken).not.toHaveBeenCalled();
    expect(onSessionExpired).not.toHaveBeenCalled();
  });

  it('normalises network, timeout, HTTP and cancellation errors', async () => {
    const { client } = setup(['network', 'timeout', { status: 500, data: { code: 'x' } }, 'wait-for-abort']);
    const controller = new AbortController();

    await expect(client.get('/a')).rejects.toMatchObject({ kind: 'network' });
    await expect(client.get('/b')).rejects.toMatchObject({ kind: 'timeout' });
    await expect(client.get('/c')).rejects.toMatchObject({ kind: 'http', status: 500, data: { code: 'x' } });
    const pending = client.get('/d', { signal: controller.signal });
    controller.abort();
    await expect(pending).rejects.toMatchObject({ kind: 'cancelled' });
  });

  it('fails fast without a configured base URL', async () => {
    const { client, server } = setup([], { baseURL: undefined });
    await expect(client.get('/x')).rejects.toMatchObject({ kind: 'config' });
    expect(server.requests).toHaveLength(0);
  });
});

describe('error policy', () => {
  it('retries only transient failures', () => {
    expect(shouldRetry(0, new ApiError('network', ''))).toBe(true);
    expect(shouldRetry(0, new ApiError('http', '', { status: 503 }))).toBe(true);
    expect(shouldRetry(0, new ApiError('http', '', { status: 404 }))).toBe(false);
    expect(shouldRetry(2, new ApiError('timeout', ''))).toBe(false);
  });

  it('never exposes technical details to users', () => {
    expect(getErrorMessage(new ApiError('http', 'GET /x failed with 500'))).not.toContain('500');
    expect(getErrorMessage(new Error('boom'))).toBe(getErrorMessage(new ApiError('http', '')));
    expect(getErrorMessage(new ApiError('session', ''))).toMatch(/session has expired/);
    // A failed login (unauthenticated 401) is not a session expiry.
    expect(getErrorMessage(new ApiError('http', '', { status: 401 }))).not.toMatch(/session/);
  });
});
