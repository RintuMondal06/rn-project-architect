# Architecture

## Runtime: recommend, then let the user decide

Existing project: keep its runtime, router and conventions (no Expo<->CLI migration without approval). Greenfield: ask, leading with a recommendation and a one-line reason from the BRD.

| Recommend | When |
|---|---|
| **Expo** (default) | Standard app needs (auth, lists, forms, camera, push, maps, payments with config plugins); small/medium team; OTA updates and EAS builds wanted |
| **Bare CLI** | Brownfield/native host app, native SDKs without config plugins, custom native build pipeline the team must own, platform-team mandate |

Example question: "Figma: do you have a design (link or exported frames)? Runtime: I recommend **Expo** - the BRD needs only standard modules and EAS/OTA saves build effort. Choose Expo or bare React Native CLI?"

Navigation: Expo -> Expo Router (React Navigation if the user prefers); CLI -> React Navigation (native stack + bottom-tabs/drawer from the blueprint `layout`). One navigation system per app. Never pin versions from memory: `npx expo install` / `npx expo install --check`.

## Layout (generated)

```text
src/
  app/            Expo Router routes (thin adapters) | React Navigation App.tsx
  navigation/     React Navigation only: types.ts, RootNavigator.tsx
  core/           config, api, session, storage, feedback (toast), errors, logging, monitoring, theme, providers
  shared/         feature-agnostic components/hooks/utils (create on second real use)
  features/<f>/   screens/ components/ hooks/ api/ state/ + index.ts (public API)
```

Create feature subfolders only when they hold files. Screens get route params as typed props (routes adapt them) and navigate with the router's hook: Expo Router `useRouter()` (typed routes), React Navigation `useNavigation()` (typed by the global `RootParamList`).

## Dependency rules (ESLint `eslint.boundaries.js` + `validate_project.py`)

- `core` and `shared` import nothing from `features`, `navigation`, `app`.
- Features import other features only via their `index.ts`; relative imports inside a feature; never `navigation`/`app`.
- Raw HTTP (`fetch`, axios) only inside `core/api`.

## State and data (generated defaults)

| Concern | Where |
|---|---|
| Server state | TanStack Query (`core/api/queryClient.ts`); feature hooks in `features/<f>/hooks` |
| HTTP | axios: `core/api/httpClient.ts` (interceptors: bearer token, `ApiError`, timeout; 401 -> one shared refresh -> retry once; sign out only when the refresh is refused, never when offline), `tokenRefresh.ts` (`POST refreshPath {refreshToken}`; adjust only `parseTokens` to the contract), `apiClient.ts` (wiring) |
| Client state | Component state first; Zustand store in `features/<f>/state` when shared across screens |
| Persistence | `secureStorage` for tokens; add MMKV/AsyncStorage + Zustand `persist` only when non-sensitive data must survive restarts |
| Session | `core/session/sessionStore.ts` (`unknown/signedOut/signedIn`) drives the auth/app flows |
| Errors / feedback | `ErrorBoundary` at the root; `showToast` / `showErrorToast`; failed mutations toast unless `meta.silent` |
| Theme | `core/theme`: light/dark `palettes.ts`, follows the OS; `APPEARANCE` in `appearance.ts` pins one palette; `useTheme()` / `makeStyles()`; navigation themed too. No in-app toggle unless the BRD asks |
| Monitoring | `core/monitoring` (Firebase only if the user chose it; else the same API as no-ops): Firebase Crashlytics (ErrorBoundary + logger breadcrumbs; uncaught errors via Crashlytics' own handler; release-build Hermes promise rejections via `globalErrorHandler`) + Analytics (screen views from route names; automatic reporting off in `firebase.json`). Never throws, off in `__DEV__`, no-op until the Firebase files exist; `identifyUser(opaqueId)` only |

Never copy server data into Zustand. Validate API responses at the feature boundary (Zod) once a contract exists.

## Component placement

- Feature-specific meaning stays in the feature.
- Promote to `shared/components` on a real second use, a stable app-wide primitive, or (Figma modes) a pattern the design repeats across frames or features: component instances, or the same structure and behaviour (screen container, sheet/modal shell, header).
- Figma modes: the design's repetition is the second use; do not wait for a second implemented screen.
- Share behaviour (structure, dismissal, safe area, presentation); similar looks alone do not justify sharing.

## Screen chrome (Figma modes)

- **Screen container:** one `shared/components/Screen` owns safe-area edges and background, optional scroll (`keyboardShouldPersistTaps="handled"`) and form keyboard handling. Screens never compose their own `SafeAreaView`/`KeyboardAvoidingView`/`ScrollView` wrapper. Keyboard: `KeyboardAvoidingView` with `padding` on iOS; verify Android on a device (edge-to-edge is the default in recent RN); add `react-native-keyboard-controller` only if the built-in fails there.
- **Status bar:** one default at the root (generated in `AppProviders`, follows the theme). A screen that differs sets it through the navigator: native-stack `statusBarStyle` screen option, or Expo Router `Stack.Screen` options; state-dependent: a focus-aware hook. Never a `<StatusBar>` element per screen: stacked screens stay mounted and the last-mounted one wins.
- **Overlays:** a sheet or dialog the design draws over another screen = shared shell (scrim, close control, container, safe-area bottom padding, dismissal) + feature content. A flow step shown as an overlay is a modal route (`presentation: 'transparentModal'` or `'formSheet'`) above the screen the design shows beneath it; otherwise render it in place. Never paint a stand-in copy of the underlying screen.

## Defaults (change only on explicit choice)

Styling: `StyleSheet` + semantic tokens + `hs/vs/ms`. Forms: React Hook Form + Zod when the first form lands. Tests: Jest + RN Testing Library, behaviour tests, no boilerplate snapshots. Package manager: existing lockfile, else npm.

## Navigation

- Typed params; pass identifiers, not domain objects. Expo Router: required params are dynamic segments.
- Auth boundary from the session store. A client guard is UX, not authorization.
- No tabs, drawer, onboarding or modals the BRD/design does not show. Tabs/drawer come from the blueprint `layout` (labels only); screens outside it push above the tabs/drawer.

## Do not add by default

Clean-Architecture layers, DI container, repository/use-case pairs, Redux, a second styling or navigation system, monorepo tooling, i18n/feature flags without a requirement, analytics events beyond screen views, generic one-use abstractions, empty folders.
