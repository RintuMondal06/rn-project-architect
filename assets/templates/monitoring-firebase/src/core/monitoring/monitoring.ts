import { getApps } from '@react-native-firebase/app';

import { logger } from '@/core/logging/logger';

import { analytics } from './analytics';
import { crashReporter } from './crashReporter';

const isFirebaseConfigured = (): boolean => {
  try {
    return getApps().length > 0;
  } catch {
    return false;
  }
};

let initialised = false;

/**
 * Collection on in release builds, off in development. Analytics stays off until this runs (firebase.json).
 * Consent (GDPR/ATT): store the user's choice (a plain, non-secure preference the app adds) and call
 * `initMonitoring(storedChoice === 'granted')` on every launch: this call overrides the previous launch's setting.
 * On a new grant also call `crashReporter.setEnabled(true)` / `analytics.setEnabled(true)`; Crashlytics applies it from
 * the next launch. To send no crash data at all before consent, also set `"crashlytics_auto_collection_enabled": false`
 * in firebase.json.
 */
export const initMonitoring = (enabled = !__DEV__): void => {
  if (initialised) return;
  initialised = true;
  // Every monitoring call is a silent no-op without the Firebase files: say so where developers look.
  if (__DEV__ && !isFirebaseConfigured()) {
    logger.warn('Firebase is not configured: crash reports and analytics are off (ARCHITECTURE.md, Firebase).');
  }
  crashReporter.setEnabled(enabled);
  analytics.setEnabled(enabled);
};

/** Call with the backend user id after login (opaque id only, never email/phone); null on sign-out. */
export const identifyUser = (id: string | null): void => {
  crashReporter.setUser(id);
  analytics.setUser(id);
};
