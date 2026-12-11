// React Native Firebase turns on by itself once both Firebase files are in the project root
// (its config plugins fail prebuild without them). Then: npx expo prebuild --clean.
const fs = require('fs');
const path = require('path');

const FIREBASE_FILES = { ios: 'GoogleService-Info.plist', android: 'google-services.json' };
const FIREBASE_PLUGINS = [
  '@react-native-firebase/app',
  '@react-native-firebase/crashlytics',
  '@react-native-firebase/analytics',
];

const pluginName = (plugin) => (Array.isArray(plugin) ? plugin[0] : plugin);

module.exports = ({ config, projectRoot }) => {
  const plugins = (config.plugins ?? []).filter((plugin) => !FIREBASE_PLUGINS.includes(pluginName(plugin)));
  const ready = Object.values(FIREBASE_FILES).every((file) => fs.existsSync(path.join(projectRoot, file)));
  if (!ready) return { ...config, plugins };
  return {
    ...config,
    ios: { ...config.ios, googleServicesFile: `./${FIREBASE_FILES.ios}` },
    android: { ...config.android, googleServicesFile: `./${FIREBASE_FILES.android}` },
    plugins: [...plugins, ...FIREBASE_PLUGINS],
  };
};
