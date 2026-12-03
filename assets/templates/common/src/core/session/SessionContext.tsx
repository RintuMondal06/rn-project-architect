import { createContext, useContext, useMemo, useState, type ReactNode } from 'react';

type SessionStatus = 'signedOut' | 'signedIn';

type SessionValue = {
  status: SessionStatus;
  setStatus: (status: SessionStatus) => void;
};

const SessionContext = createContext<SessionValue | null>(null);

// Local shell state only. Real authentication is backend work and out of scope here.
export const SessionProvider = ({ children }: { children: ReactNode }) => {
  const [status, setStatus] = useState<SessionStatus>('signedOut');
  const value = useMemo(() => ({ status, setStatus }), [status]);
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
};

export const useSession = (): SessionValue => {
  const value = useContext(SessionContext);
  if (!value) throw new Error('useSession must be used inside SessionProvider');
  return value;
};
