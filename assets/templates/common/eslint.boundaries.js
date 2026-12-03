// Layer rules, also enforced by scripts/validate_project.py.
// Spread into your flat ESLint config:  module.exports = [ ...base, ...require('./eslint.boundaries') ];
const restrict = (patterns) => ({ 'no-restricted-imports': ['error', { patterns }] });

const lowerLayers = [
  {
    group: ['@/features', '@/features/**', '@/navigation/**', '@/app/**'],
    message: 'core/shared must not depend on features, navigation or app.',
  },
];

module.exports = [
  { files: ['src/core/**/*.{ts,tsx}'], rules: restrict(lowerLayers) },
  { files: ['src/shared/**/*.{ts,tsx}'], rules: restrict(lowerLayers) },
  {
    files: ['src/features/**/*.{ts,tsx}'],
    rules: restrict([
      {
        group: ['@/features/*/**'],
        message: 'Import another feature only via its index (@/features/<name>); use relative paths inside a feature.',
      },
      { group: ['@/navigation/**', '@/app/**'], message: 'Features must not depend on navigation or app.' },
    ]),
  },
];
