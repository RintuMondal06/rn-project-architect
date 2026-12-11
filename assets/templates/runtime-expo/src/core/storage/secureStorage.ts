import * as SecureStore from 'expo-secure-store';

/** Keychain (iOS) / Keystore (Android) for tokens and secrets. Keys: letters, digits, `.`, `-`, `_`. */
// Readable after the first unlock (so background/prewarmed launches keep the session); never synced to another device.
const OPTIONS: SecureStore.SecureStoreOptions = { keychainAccessible: SecureStore.AFTER_FIRST_UNLOCK_THIS_DEVICE_ONLY };

export const secureStorage = {
  getItem: (key: string): Promise<string | null> => SecureStore.getItemAsync(key, OPTIONS),
  setItem: (key: string, value: string): Promise<void> => SecureStore.setItemAsync(key, value, OPTIONS),
  removeItem: (key: string): Promise<void> => SecureStore.deleteItemAsync(key, OPTIONS),
};
