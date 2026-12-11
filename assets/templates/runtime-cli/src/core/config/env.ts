type AppEnv = 'development' | 'production';

type EnvConfig = {
  readonly appEnv: AppEnv;
  readonly apiUrl: string | undefined;
  /** Token refresh path from the API contract (e.g. /auth/refresh). Unset = a 401 signs the user out. */
  readonly authRefreshPath: string | undefined;
};

// Values here ship inside the app binary and are public. Never put secrets here.
// TODO: set apiUrl and authRefreshPath per environment from the API contract. Adopt react-native-config
// only when build flavours (e.g. staging) are required.
const ENVIRONMENTS: Record<AppEnv, EnvConfig> = {
  development: { appEnv: 'development', apiUrl: undefined, authRefreshPath: undefined },
  production: { appEnv: 'production', apiUrl: undefined, authRefreshPath: undefined },
};

export const env: EnvConfig = ENVIRONMENTS[__DEV__ ? 'development' : 'production'];
