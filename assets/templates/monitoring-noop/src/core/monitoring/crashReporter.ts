// @rn-architect:monitoring-noop - no crash reporting vendor chosen at setup (Firebase declined).
export type CrashReporter = {
  recordError: (error: unknown, label?: string) => void;
  /** Breadcrumb attached to the next crash report. Never pass personal data or tokens. */
  breadcrumb: (message: string) => void;
  setUser: (id: string | null) => void;
  setEnabled: (enabled: boolean) => void;
};

const ignore = (): void => undefined;

/**
 * App-owned crash reporting API, currently a no-op (errors are still logged by `core/logging/logger`).
 * ErrorBoundary, the global error handler and the logger call it unchanged; to add a vendor implement these methods
 * here, or set `"firebase": true` in .rn-architect/blueprint.json and rerun `scaffold.py generate --refresh`.
 */
export const crashReporter: CrashReporter = { recordError: ignore, breadcrumb: ignore, setUser: ignore, setEnabled: ignore };
