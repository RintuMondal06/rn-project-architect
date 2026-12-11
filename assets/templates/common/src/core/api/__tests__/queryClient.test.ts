import { showErrorToast } from '@/core/feedback/toast';

import { ApiError } from '../ApiError';
import { createQueryClient } from '../queryClient';

jest.mock('@/core/feedback/toast', () => ({ showErrorToast: jest.fn() }));

const runFailingMutation = async (meta?: Record<string, unknown>) => {
  const client = createQueryClient();
  const mutation = client.getMutationCache().build(client, {
    mutationFn: () => Promise.reject(new ApiError('http', '', { status: 500 })),
    meta,
    gcTime: 0, // no 5-minute GC timer left behind to keep Jest alive
  });
  await mutation.execute(undefined).catch(() => undefined);
};

describe('queryClient', () => {
  beforeEach(() => jest.mocked(showErrorToast).mockClear());

  it('toasts failed mutations by default', async () => {
    await runFailingMutation();
    expect(showErrorToast).toHaveBeenCalledTimes(1);
  });

  it('stays quiet for silent mutations', async () => {
    await runFailingMutation({ silent: true });
    expect(showErrorToast).not.toHaveBeenCalled();
  });
});
