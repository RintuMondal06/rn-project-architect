# Security, Quality, Validation, Report

## Security baseline

- No real secrets, keys, tokens or signing files in the repo. `.env.example` has names and safe placeholders only; real `.env*` are gitignored. Anything bundled in the client is public.
- Sensitive values (tokens) go in platform secure storage, never plain AsyncStorage/MMKV.
- Never log tokens, passwords, OTPs, personal identifiers or raw payloads. The logger redacts sensitive keys (shallow) and filters by environment.
- Read config through one typed module (`core/config/env.ts`); validate at startup with actionable, non-sensitive errors.
- Request only permissions the BRD justifies; document each.
- Check new native libraries for maintenance, peer deps and advisories (`npm audit` when available). Add no WebView unless required.
- A client route guard is not authorization; backend enforcement is future work.
- Firebase (when chosen): `GoogleService-Info.plist` / `google-services.json` are per-environment config, not secrets, but keep production ones out of public repos. Analytics/Crashlytics get opaque user ids and event names only, never PII; disclose collection in the store privacy forms.

## API scope

Generated (always): `core/api` axios transport (interceptors: `ApiError`, timeout/cancel, bearer token, single-flight 401 refresh + one retry, sign-out only when the refresh is refused), TanStack Query client, session store. Base URL and refresh path come from config; unset = `config` error (refresh unset = sign out on 401).
Only from a provided API contract (OpenAPI, documented endpoints): `features/<f>/api/*.ts` endpoint functions, response validation, query/mutation hooks, login wiring, the refresh response shape (`parseTokens`).
Never: invented URLs, payloads or models; screens calling `apiClient` directly; mocks presented as integration.

## Code quality

Strict TS; typed route params; no `any` without a constrained, explained use; no suppressed compiler/lint rules to pass; no dead code, unused packages or speculative abstractions; accessible labels and touch targets in implemented UI; loading/empty/error states only where the requirement or interaction needs them.

## Dependency currency

Latest means the newest version the platform supports, never a newer major it does not:
- Runtime: the latest Expo SDK (`create-expo-app@latest`, npm `latest` tag; never `next`/canary) or the latest RN release (`@react-native-community/cli@latest init`).
- Native and SDK-bound packages: `npx expo install` (Expo) or the version the RN release pins (`react`, `@react-native/*`); never upgrade React apart from React Native.
- Everything else: the newest version whose peer ranges accept the installed toolchain. Before a major bump check `npm view <pkg> peerDependencies`; hold back and say why when a peer forbids it (e.g. TypeScript while `typescript-eslint` caps it, ESLint while `@react-native/eslint-config`/`eslint-plugin-react` cap it, Babel 8 while `@react-native/babel-preset` needs Babel 7).
- CI: current majors of GitHub Actions (`actions/checkout`, `actions/setup-node`) and the active Node LTS.
- Check with `npm outdated` and read the `Latest` column against `npm view <pkg> dist-tags`; report what is held back and why.

## Validation ladder (report each: passed / failed / not run / blocked)

1. `python3 scripts/validate_project.py <proj>` (quiet; prints only problems): screens have files and routes, no orphans, layer rules, raw HTTP only in `core/api`, placeholders contain no UI, foundation files/deps/scripts present, `.env` ignored, docs.
2. Install consistency: `npx expo install --check` + `npx expo-doctor` (Expo) or a clean package-manager install; `npm outdated` reviewed per Dependency currency.
3. `npm run typecheck`, `npm run lint` (0 errors, 0 warnings), `npm test` (generated suites: API client + refresh, query client, error boundary, session, logger, theme, monitoring, providers, navigation incl. every tab/drawer item).
4. Bundle: `npx expo export --platform android` or `npx react-native bundle --platform android --dev false --entry-file index.js --bundle-output /tmp/main.jsbundle`.
5. Native: `scaffold.py native` done (Firebase only); Expo `npx expo prebuild --clean` (Firebase plugins on only with both Firebase files); CLI `pod install` + simulator/emulator build, only if the toolchain exists. RN Firebase needs dynamic iOS frameworks; follow `pod install`'s message if the installed version says otherwise.
6. Figma mode: no temporary Figma asset URLs or raw hex/px in `src/` outside `core/theme`; visual comparison per "Visual comparison" below.

## Visual comparison (Figma modes)

- Only if the app can run. If the user stops it to review manually, report "not run".
- References: `design/frames/<screenId>.png` from the design phase (Figma Make: `references/figma-make.md` step 6); fetch and save any missing ones before comparing.
- Device: logical width = frame width. None installed: create one when the device type exists (`xcrun simctl create`), else use the nearest width and record the difference in `DESIGN_SYSTEM.md`. A device the user names wins.
- Wait for the first JS bundle to finish before capturing; a launch-screen capture is not a comparison.
- Reach screens through the app with tap automation if installed (Maestro, `idb`, `adb shell input tap`). Otherwise temporarily change the start route: back up the navigator file first, restore it byte for byte, confirm with `diff` before finishing; never leave or commit the change.
- Compare: layout, type, colour, spacing, asset position and proportion, scroll, status bar, keyboard. Fix high-impact differences; re-capture after every fix.
- Report: screens compared, screens not compared or not re-checked after the last fix, device and width difference. Never claim pixel-perfect without a real comparison.

## Final report (<= 15 lines)

Runtime + navigation (and why); mode; feature/screen counts; foundation modules; validation results per ladder step; assumptions, open questions, and work deliberately not done (endpoints without a contract, undesigned UI). Call it a generated foundation, not production-ready.
