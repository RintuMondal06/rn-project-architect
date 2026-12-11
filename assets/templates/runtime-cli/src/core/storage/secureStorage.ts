import * as Keychain from 'react-native-keychain';

/** Keychain (iOS) / Keystore (Android) for tokens and secrets. One keychain service per key. */
export const secureStorage = {
  getItem: async (key: string): Promise<string | null> => {
    const credentials = await Keychain.getGenericPassword({ service: key });
    return credentials ? credentials.password : null;
  },
  setItem: async (key: string, value: string): Promise<void> => {
    // Readable after the first unlock (so background/prewarmed launches keep the session); never synced to another device.
    await Keychain.setGenericPassword(key, value, {
      service: key,
      accessible: Keychain.ACCESSIBLE.AFTER_FIRST_UNLOCK_THIS_DEVICE_ONLY,
    });
  },
  removeItem: async (key: string): Promise<void> => {
    await Keychain.resetGenericPassword({ service: key });
  },
};
