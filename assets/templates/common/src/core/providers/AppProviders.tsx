import type { ReactNode } from 'react';

import { SessionProvider } from '@/core/session/SessionContext';

export const AppProviders = ({ children }: { children: ReactNode }) => (
  <SessionProvider>{children}</SessionProvider>
);
