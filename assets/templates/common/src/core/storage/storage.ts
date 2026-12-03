export type KeyValueStorage = {
  getString: (key: string) => string | undefined;
  set: (key: string, value: string) => void;
  remove: (key: string) => void;
};

export const createMemoryStorage = (): KeyValueStorage => {
  const entries = new Map<string, string>();
  return {
    getString: (key) => entries.get(key),
    set: (key, value) => {
      entries.set(key, value);
    },
    remove: (key) => {
      entries.delete(key);
    },
  };
};

// TODO: bind a persistent adapter when persistence is required: MMKV for plain data,
// the platform secure store (Keychain/Keystore) for tokens. Never store secrets in plain storage.
