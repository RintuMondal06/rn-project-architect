import {
  getCrashlytics,
  log,
  recordError,
  setCrashlyticsCollectionEnabled,
  setUserId,
} from '@react-native-firebase/crashlytics';

import { safely } from './safely';

/** Firebase Crashlytics behind an app-owned API; swap the vendor here only. */
export const crashReporter = {
  /**
   * Non-fatal error (fatal native/JS crashes are captured automatically). The label goes in as a breadcrumb:
   * passed as Crashlytics' jsErrorName it would become a fake top stack frame and merge unrelated issues.
   */
  recordError: (error: unknown, label?: string) =>
    safely(() => {
      const crashlytics = getCrashlytics();
      if (label) log(crashlytics, `error source: ${label}`);
      recordError(crashlytics, error instanceof Error ? error : new Error(String(error)));
    }),
  /** Breadcrumb attached to the next crash report. Never pass personal data or tokens. */
  breadcrumb: (message: string) => safely(() => log(getCrashlytics(), message)),
  setUser: (id: string | null) => safely(() => setUserId(getCrashlytics(), id ?? '')),
  setEnabled: (enabled: boolean) => safely(() => setCrashlyticsCollectionEnabled(getCrashlytics(), enabled)),
};
