// Reanimated (installed with a drawer layout) loads its worklets through this resolver under Jest.
const reanimatedResolver = (() => {
  try {
    return require.resolve('react-native-reanimated/jest/resolver');
  } catch {
    return undefined;
  }
})();

module.exports = {
  preset: 'jest-expo',
  setupFiles: ['<rootDir>/jest.setup.ts'],
  // `.svg` first: Jest applies only the first matching pattern, and `@/assets/x.svg` also matches the alias.
  moduleNameMapper: { '\\.svg$': '<rootDir>/jest/svgMock.tsx', '^@/(.*)$': '<rootDir>/src/$1' },
  ...(reanimatedResolver && { resolver: reanimatedResolver }),
  testPathIgnorePatterns: ['/node_modules/', '/android/', '/ios/', '/design/'],
  transformIgnorePatterns: [
    'node_modules/(?!((jest-)?react-native|@react-native(-community)?)|expo(nent)?|@expo(nent)?/.*|@expo-google-fonts/.*|react-navigation|@react-navigation/.*|react-native-toast-message|standard-navigation)',
  ],
};
