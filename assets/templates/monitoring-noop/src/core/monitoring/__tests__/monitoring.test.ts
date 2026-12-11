// @rn-architect:monitoring-noop
import { analytics } from '../analytics';
import { crashReporter } from '../crashReporter';
import { identifyUser, initMonitoring } from '../monitoring';

describe('monitoring (no vendor)', () => {
  it('keeps the monitoring API callable and never throws', () => {
    expect(() => {
      initMonitoring(true);
      identifyUser('user-1');
      identifyUser(null);
      crashReporter.recordError(new Error('boom'), 'test');
      crashReporter.breadcrumb('step');
      analytics.screen('Home');
      analytics.track('order_submitted', { items: 2 });
    }).not.toThrow();
  });
});
