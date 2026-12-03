type AppEnv = 'development' | 'staging' | 'production';

const APP_ENVS: readonly AppEnv[] = ['development', 'staging', 'production'];

const parseAppEnv = (value: string | undefined): AppEnv => {
  const match = APP_ENVS.find((candidate) => candidate === value);
  if (!match) {
    throw new Error(`EXPO_PUBLIC_APP_ENV must be one of: ${APP_ENVS.join(', ')}`);
  }
  return match;
};

// Every EXPO_PUBLIC_* value is bundled into the app and is public. Never put secrets here.
export const env = {
  appEnv: parseAppEnv(process.env.EXPO_PUBLIC_APP_ENV ?? (__DEV__ ? 'development' : undefined)),
} as const;
