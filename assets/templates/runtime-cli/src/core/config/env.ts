type AppEnv = 'development' | 'production';

// Values here ship inside the app and are public. Never put secrets here.
// TODO: adopt react-native-config (or similar) if per-environment values are required.
export const env: { readonly appEnv: AppEnv } = {
  appEnv: __DEV__ ? 'development' : 'production',
};
