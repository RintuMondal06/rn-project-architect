# Architecture

## Selection (first match wins)

1. Existing project: keep its runtime, router and conventions. No Expo<->CLI migration without approval.
2. Explicit user choice.
3. BRD/native needs.
4. Greenfield default: **Expo**. Choose CLI only when native project ownership or an unsupported native module is genuinely required (never "because it scales").

| Runtime | Navigation default |
|---|---|
| Expo | Expo Router (`expo-router`), unless the user or repo prefers React Navigation |
| CLI | React Navigation (native-stack) |

One navigation system per app. Verify versions with `npx expo install --check` / `expo-doctor` or installed peer deps; never pin versions from memory. Expo Go may not run native modules: check for a development build.

## Layout

```text
src/
  app/            # Expo Router: route files only (thin re-exports) | React Navigation: App.tsx root
  core/           # config, theme (tokens, scale), logging, storage, session, providers
  shared/         # feature-agnostic components, hooks, utils (create only when used)
  features/<name>/{screens,components,hooks,state}/ + index.ts (public API)
  navigation/     # React Navigation only: types.ts, RootNavigator.tsx
```

Create folders only when they hold files. Expo Router route files re-export screens from `features/`.

## Dependency rules (enforced by `eslint.boundaries.js` and `validate_project.py`)

- `core` imports nothing from `features`, `navigation`, `app`.
- `shared` imports only `core`.
- `features/x` imports `core`, `shared`, and other features only via their `index.ts`; never `navigation`/`app`. Use relative imports inside a feature.
- No circular dependencies.

## Component placement

Feature-specific meaning or data contract -> stays in the feature. Promote to `shared/components` only on a real second use or a stable app-wide primitive. Similar looks alone do not justify sharing. Avoid components with many unrelated props.

## State and data

Local state first; context for stable app-wide concerns (session shell, theme). Add Zustand/Redux Toolkit only for coordinated cross-screen client state or on request. No server-state library until API integration exists (it is out of scope here; note in ARCHITECTURE.md where it will go).

## Defaults (change only on explicit choice)

| Concern | Default |
|---|---|
| Styling | `StyleSheet` + semantic tokens + `hs/vs/ms` scaling (`core/theme`) |
| Forms | none until forms exist; then React Hook Form + Zod |
| Storage | interface in `core/storage`; MMKV for plain data, platform secure store for secrets |
| Localization / multi-theme | off unless required |
| Tests | Jest + RN Testing Library; focused tests, no boilerplate snapshots |
| Package manager | existing lockfile; else npm |

## Navigation

- Typed route params; pass identifiers, not mutable domain objects.
- Model auth/role boundary explicitly (public vs app flow). A client guard is UX, not authorization.
- Do not add tabs, drawer, onboarding or modals the BRD/design does not show.
- Validate deep links before routing to sensitive screens.

## Do not add by default

Clean-Architecture layers per feature, DI container, repository/use-case pairs for placeholders, global store, second styling or navigation system, monorepo tooling for one app, generic one-use abstractions, empty folders. State the concrete problem before adding any abstraction.
