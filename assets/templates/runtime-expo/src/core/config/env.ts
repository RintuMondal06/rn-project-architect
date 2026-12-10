type AppEnv = 'development' | 'staging' | 'production';

const APP_ENVS: readonly AppEnv[] = ['development', 'staging', 'production'];

const blankToUndefined = (value: string | undefined) => (value ? value : undefined);

const parseAppEnv = (value: string | undefined): AppEnv => {
  if (!value) return __DEV__ ? 'development' : 'production';
  const match = APP_ENVS.find((candidate) => candidate === value);
  if (!match) throw new Error(`EXPO_PUBLIC_APP_ENV must be one of: ${APP_ENVS.join(', ')}`);
  return match;
};

// Every EXPO_PUBLIC_* value is bundled into the app and is public. Never put secrets here.
// Expo inlines only static `process.env.EXPO_PUBLIC_*` references: do not destructure process.env.
export const env = {
  appEnv: parseAppEnv(process.env.EXPO_PUBLIC_APP_ENV),
  /** Missing until the backend is known; the API client then fails with a `config` error. */
  apiUrl: blankToUndefined(process.env.EXPO_PUBLIC_API_URL),
  /** Token refresh path from the API contract (e.g. /auth/refresh). Unset = a 401 signs the user out. */
  authRefreshPath: blankToUndefined(process.env.EXPO_PUBLIC_AUTH_REFRESH_PATH),
} as const;
