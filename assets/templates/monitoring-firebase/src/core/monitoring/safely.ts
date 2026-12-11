/**
 * Runs a monitoring call without ever affecting the app: Firebase throws synchronously when it is
 * not configured yet (no google-services files, Expo Go) and some calls return promises that reject.
 */
export const safely = (call: () => unknown): void => {
  try {
    const result = call();
    if (result instanceof Promise) result.catch(() => undefined);
  } catch {
    // Monitoring is best-effort by design.
  }
};
