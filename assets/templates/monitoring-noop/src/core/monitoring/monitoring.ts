// @rn-architect:monitoring-noop - crash reporting and analytics not set up (Firebase declined).
import { analytics } from './analytics';
import { crashReporter } from './crashReporter';

/** Same contract as the Firebase version, so adding a vendor later changes no call site. */
export const initMonitoring = (enabled = !__DEV__): void => {
  crashReporter.setEnabled(enabled);
  analytics.setEnabled(enabled);
};

/** Call with the backend user id after login (opaque id only, never email/phone); null on sign-out. */
export const identifyUser = (id: string | null): void => {
  crashReporter.setUser(id);
  analytics.setUser(id);
};
