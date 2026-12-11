import {
  getAnalytics,
  logEvent,
  logScreenView,
  setAnalyticsCollectionEnabled,
  setUserId,
} from '@react-native-firebase/analytics';

import { safely } from './safely';

type EventParams = Record<string, string | number | boolean>;

/** Firebase Analytics behind an app-owned API; swap the vendor here only. */
export const analytics = {
  /** snake_case event names; no personal data in params. */
  track: (name: string, params?: EventParams) => safely(() => logEvent(getAnalytics(), name, params)),
  /** Route pattern, not the concrete URL (no ids or personal data). */
  screen: (name: string) => safely(() => logScreenView(getAnalytics(), { screen_name: name, screen_class: name })),
  setUser: (id: string | null) => safely(() => setUserId(getAnalytics(), id)),
  setEnabled: (enabled: boolean) => safely(() => setAnalyticsCollectionEnabled(getAnalytics(), enabled)),
};
