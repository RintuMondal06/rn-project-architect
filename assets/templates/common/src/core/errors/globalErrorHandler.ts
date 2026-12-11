import { logger } from '@/core/logging/logger';
import { crashReporter } from '@/core/monitoring/crashReporter';

type HermesRuntime = {
  enablePromiseRejectionTracker?: (options: {
    allRejections: boolean;
    onUnhandled: (id: number, rejection: unknown) => void;
  }) => void;
};

const hermesRuntime = (): HermesRuntime | undefined =>
  'HermesInternal' in globalThis ? (globalThis as { HermesInternal?: HermesRuntime }).HermesInternal : undefined;

let installed = false;

/**
 * Uncaught JS errors: logged, then handed to the previous handler (Firebase Crashlytics installs its own when
 * monitoring starts, before this in AppProviders, and reports them).
 * Unhandled promise rejections: React Native tracks Hermes promises only in development and Crashlytics' tracker
 * does not see them, so release builds report them here as non-fatal errors.
 */
export const installGlobalErrorHandler = ({ trackRejections = !__DEV__ }: { trackRejections?: boolean } = {}): void => {
  if (installed) return;
  installed = true;
  const previous = ErrorUtils.getGlobalHandler();
  ErrorUtils.setGlobalHandler((error: Error, isFatal?: boolean) => {
    logger.error('Uncaught JS error', { name: error.name, message: error.message, isFatal: Boolean(isFatal) });
    previous(error, isFatal);
  });
  if (trackRejections) {
    hermesRuntime()?.enablePromiseRejectionTracker?.({
      allRejections: true,
      onUnhandled: (_id, rejection) => {
        logger.error('Unhandled promise rejection', { name: rejection instanceof Error ? rejection.name : 'unknown' });
        crashReporter.recordError(rejection, 'unhandled_rejection');
      },
    });
  }
};
