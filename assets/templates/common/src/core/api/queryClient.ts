import { focusManager, MutationCache, QueryClient } from '@tanstack/react-query';
import { AppState, Platform } from 'react-native';

import { showErrorToast } from '@/core/feedback/toast';

import { isApiError } from './ApiError';

const MAX_RETRIES = 2;
const STALE_TIME_MS = 30_000;

/** Retry only transient failures: network, timeout, 5xx. Never retry 4xx or config errors. */
export const shouldRetry = (failureCount: number, error: unknown): boolean => {
  if (failureCount >= MAX_RETRIES || !isApiError(error)) return false;
  if (error.kind === 'network' || error.kind === 'timeout') return true;
  return error.kind === 'http' && (error.status ?? 0) >= 500;
};

/**
 * Failed mutations show a safe error toast by default; opt out per mutation with `meta: { silent: true }`
 * when the screen renders the error itself. Query errors are rendered inline by the screen.
 */
export const createQueryClient = (): QueryClient =>
  new QueryClient({
    mutationCache: new MutationCache({
      onError: (error, _variables, _context, mutation) => {
        // Cancelled requests (navigation away, sign-out mid-request) are not failures the user needs to see.
        if (!mutation.meta?.silent && !(isApiError(error) && error.kind === 'cancelled')) showErrorToast(error);
      },
    }),
    defaultOptions: {
      queries: { retry: shouldRetry, staleTime: STALE_TIME_MS },
      mutations: { retry: false },
    },
  });

/** React Native has no window focus: refetch stale queries when the app returns to the foreground. */
export const subscribeAppFocus = (): (() => void) => {
  const subscription = AppState.addEventListener('change', (status) => {
    if (Platform.OS !== 'web') focusManager.setFocused(status === 'active');
  });
  return () => subscription.remove();
};
