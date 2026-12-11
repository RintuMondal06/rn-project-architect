import * as firebaseAnalytics from '@react-native-firebase/analytics';
import type * as FirebaseApp from '@react-native-firebase/app';
import * as firebaseCrashlytics from '@react-native-firebase/crashlytics';

import { logger } from '@/core/logging/logger';

import { analytics } from '../analytics';
import { crashReporter } from '../crashReporter';
import type * as Monitoring from '../monitoring';
import { identifyUser, initMonitoring } from '../monitoring';

describe('monitoring', () => {
  beforeEach(() => jest.clearAllMocks());

  it('disables collection when not enabled (development builds)', () => {
    initMonitoring(false);
    expect(firebaseCrashlytics.setCrashlyticsCollectionEnabled).toHaveBeenCalledWith(expect.anything(), false);
    expect(firebaseAnalytics.setAnalyticsCollectionEnabled).toHaveBeenCalledWith(expect.anything(), false);
  });

  it('identifies and clears the user in both tools', () => {
    identifyUser('user-1');
    identifyUser(null);
    expect(firebaseCrashlytics.setUserId).toHaveBeenLastCalledWith(expect.anything(), '');
    expect(firebaseAnalytics.setUserId).toHaveBeenLastCalledWith(expect.anything(), null);
  });

  it('records non-Error values as errors and tracks screens and events', () => {
    crashReporter.recordError('boom', 'test');
    analytics.screen('Home');
    analytics.track('order_submitted', { items: 2 });
    // The label is a breadcrumb, never Crashlytics' jsErrorName (that would fake the top stack frame).
    expect(firebaseCrashlytics.log).toHaveBeenCalledWith(expect.anything(), 'error source: test');
    expect(firebaseCrashlytics.recordError).toHaveBeenCalledWith(expect.anything(), new Error('boom'));
    expect(firebaseAnalytics.logScreenView).toHaveBeenCalledWith(expect.anything(), { screen_name: 'Home', screen_class: 'Home' });
    expect(firebaseAnalytics.logEvent).toHaveBeenCalledWith(expect.anything(), 'order_submitted', { items: 2 });
  });

  it('turns warnings into breadcrumbs without their context', () => {
    jest.spyOn(console, 'warn').mockImplementation(() => undefined);
    logger.warn('Slow response', { userEmail: 'x@y.z' });
    expect(firebaseCrashlytics.log).toHaveBeenCalledWith(expect.anything(), '[warn] Slow response');
  });
});

describe('monitoring without Firebase configured', () => {
  it('never throws into the app', () => {
    jest.mocked(firebaseCrashlytics.getCrashlytics).mockImplementationOnce(() => {
      throw new Error("No Firebase App '[DEFAULT]' has been created");
    });
    expect(() => crashReporter.breadcrumb('x')).not.toThrow();
  });

  it('warns developers once that crash reports and analytics are off', () => {
    const warn = jest.spyOn(console, 'warn').mockImplementation(() => undefined);
    warn.mockClear();
    jest.isolateModules(() => {
      const firebaseApp = jest.requireMock<typeof FirebaseApp>('@react-native-firebase/app');
      jest.mocked(firebaseApp.getApps).mockReturnValueOnce([]);
      const isolated = jest.requireActual<typeof Monitoring>('../monitoring');
      isolated.initMonitoring(false);
      isolated.initMonitoring(false);
    });
    expect(warn).toHaveBeenCalledTimes(1);
    expect(String(warn.mock.calls[0][0])).toContain('Firebase is not configured');
  });
});
