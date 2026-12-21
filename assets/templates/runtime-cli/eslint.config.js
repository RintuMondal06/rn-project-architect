// ESLint 9 flat config: React Native rules + the layer boundaries in eslint.boundaries.js.
const rnConfig = require('@react-native/eslint-config/flat');

const boundaries = require('./eslint.boundaries');

module.exports = [
  ...rnConfig,
  ...boundaries,
  { ignores: ['android/**', 'ios/**', 'vendor/**', 'coverage/**', '.bundle/**', 'design/**'] },
];
