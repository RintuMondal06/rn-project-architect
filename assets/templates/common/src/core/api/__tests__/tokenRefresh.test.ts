import { createTokenRefresher } from '../tokenRefresh';

import { fakeServer, type Reply } from '../testing/fakeServer';

type RefresherConfig = Parameters<typeof createTokenRefresher>[0];

const setup = (reply: Reply, overrides: Partial<RefresherConfig> = {}, refreshToken: string | null = 'refresh-1') => {
  const server = fakeServer(reply);
  const saveTokens = jest.fn(async () => undefined);
  const refresh = createTokenRefresher({
    baseURL: 'https://api.test',
    refreshPath: '/auth/refresh',
    beginRefresh: async () => ({ refreshToken, saveTokens }),
    adapter: server.adapter,
    ...overrides,
  });
  return { refresh, server, saveTokens };
};

describe('createTokenRefresher', () => {
  it('posts the refresh token and stores rotated tokens', async () => {
    const { refresh, server, saveTokens } = setup({ status: 200, data: { accessToken: 'a2', refreshToken: 'r2' } });

    await expect(refresh()).resolves.toBe('a2');
    expect(server.requests[0].url).toBe('/auth/refresh');
    expect(server.requests[0].data).toBe('{"refreshToken":"refresh-1"}');
    expect(saveTokens).toHaveBeenCalledWith({ accessToken: 'a2', refreshToken: 'r2' });
  });

  it('keeps the previous refresh token when the server does not rotate it', async () => {
    const { refresh, saveTokens } = setup({ status: 200, data: { accessToken: 'a2' } });
    await refresh();
    expect(saveTokens).toHaveBeenCalledWith({ accessToken: 'a2', refreshToken: 'refresh-1' });
  });

  it('reports refused, failed, malformed and unconfigured refreshes as typed errors', async () => {
    await expect(setup({ status: 200, data: {} }).refresh()).rejects.toMatchObject({ kind: 'parse' });
    await expect(setup({ status: 200 }, { refreshPath: undefined }).refresh()).rejects.toMatchObject({ kind: 'config' });
    await expect(setup({ status: 401 }).refresh()).rejects.toMatchObject({ kind: 'http', status: 401 });
    await expect(setup('network').refresh()).rejects.toMatchObject({ kind: 'network' });
    await expect(setup({ status: 200 }, {}, null).refresh()).rejects.toMatchObject({
      kind: 'config',
    });
  });
});
