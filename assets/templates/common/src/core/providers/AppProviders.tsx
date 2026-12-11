import { QueryClientProvider, type QueryClient } from '@tanstack/react-query';
import { useEffect, useState, type ReactNode } from 'react';
import { StatusBar } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { createQueryClient, subscribeAppFocus } from '@/core/api/queryClient';
import { ErrorBoundary } from '@/core/errors/ErrorBoundary';
import { installGlobalErrorHandler } from '@/core/errors/globalErrorHandler';
import { ToastHost } from '@/core/feedback/toast';
import { initMonitoring } from '@/core/monitoring/monitoring';
import { useSessionStore } from '@/core/session/sessionStore';
import { useAppFonts } from '@/core/theme/useAppFonts';
import { useTheme } from '@/core/theme/useTheme';

/** Restore the session at startup; drop cached server data on every sign-out and sign-in (user switch included). */
const useSessionLifecycle = (queryClient: QueryClient) => {
  useEffect(() => {
    useSessionStore.getState().hydrate();
    return useSessionStore.subscribe((state, previous) => {
      if (state.version !== previous.version) queryClient.clear();
    });
  }, [queryClient]);
};

const useAppServices = () => {
  useEffect(() => {
    initMonitoring();
    installGlobalErrorHandler();
  }, []);
  useEffect(subscribeAppFocus, []);
};

export const AppProviders = ({ children }: { children: ReactNode }) => {
  const [queryClient] = useState(createQueryClient);
  const { scheme } = useTheme();
  const fontsReady = useAppFonts();
  useAppServices();
  useSessionLifecycle(queryClient);

  return (
    <ErrorBoundary>
      <SafeAreaProvider>
        <QueryClientProvider client={queryClient}>
          <StatusBar barStyle={scheme === 'dark' ? 'light-content' : 'dark-content'} />
          {fontsReady ? children : null}
          <ToastHost />
        </QueryClientProvider>
      </SafeAreaProvider>
    </ErrorBoundary>
  );
};
