// https://docs.expo.dev/guides/using-eslint/
const { defineConfig } = require('eslint/config');
const expoConfig = require('eslint-config-expo/flat');

const boundaries = require('./eslint.boundaries');

module.exports = defineConfig([expoConfig, ...boundaries, { ignores: ['dist/*', '.expo/*', 'coverage/*', 'design/**'] }]);
