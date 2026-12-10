import { logger } from '@/core/logging/logger';
import type * as LoggerModule from '@/core/logging/logger';
import type * as CrashReporterModule from '@/core/monitoring/crashReporter';

import { installGlobalErrorHandler } from '../globalErrorHandler';
import type * as HandlerModule from '../globalErrorHandler';

describe('installGlobalErrorHandler', () => {
  it('logs uncaught errors, then delegates to the previous handler', () => {
    const previous = jest.fn();
    ErrorUtils.setGlobalHandler(previous);
    const logError = jest.spyOn(logger, 'error').mockImplementation(() => undefined);

    installGlobalErrorHandler();
    const error = new Error('boom');
    ErrorUtils.getGlobalHandler()(error, true);

    expect(logError).toHaveBeenCalledWith('Uncaught JS error', { name: 'Error', message: 'boom', isFatal: true });
    expect(previous).toHaveBeenCalledWith(error, true);
  });

  it('reports unhandled promise rejections in release builds', () => {
    type Tracker = { onUnhandled: (id: number, rejection: unknown) => void };
    const enablePromiseRejectionTracker = jest.fn<void, [Tracker]>();
    Object.assign(globalThis, { HermesInternal: { enablePromiseRejectionTracker } });

    // A fresh module instance: the handler above is already installed once in this file.
    let recordError: jest.SpyInstance | undefined;
    jest.isolateModules(() => {
      const isolatedLogger = jest.requireActual<typeof LoggerModule>('@/core/logging/logger').logger;
      jest.spyOn(isolatedLogger, 'error').mockImplementation(() => undefined);
      const { crashReporter } = jest.requireActual<typeof CrashReporterModule>('@/core/monitoring/crashReporter');
      recordError = jest.spyOn(crashReporter, 'recordError').mockImplementation(() => undefined);
      jest.requireActual<typeof HandlerModule>('../globalErrorHandler').installGlobalErrorHandler({ trackRejections: true });
    });
    const rejection = new Error('nobody awaited me');
    enablePromiseRejectionTracker.mock.calls[0][0].onUnhandled(1, rejection);

    expect(recordError).toHaveBeenCalledWith(rejection, 'unhandled_rejection');
    Reflect.deleteProperty(globalThis, 'HermesInternal');
  });
});
