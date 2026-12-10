import { logger } from '../logger';

describe('logger', () => {
  afterEach(() => jest.restoreAllMocks());

  it('redacts sensitive keys', () => {
    const warn = jest.spyOn(console, 'warn').mockImplementation(() => undefined);
    logger.warn('login', { accessToken: 'abc', password: 'p', userId: 7 });
    expect(warn).toHaveBeenCalledWith('[warn] login', { accessToken: '[redacted]', password: '[redacted]', userId: 7 });
  });
});
