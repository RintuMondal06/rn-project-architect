#!/usr/bin/env python3
"""rn-project-architect scaffolder (stdlib only).

  scaffold.py generate BLUEPRINT PROJECT [--configure] [--refresh]
      Copy the foundation templates, write screen stubs, navigation, tests and docs from the blueprint.
      Never overwrites existing files. --refresh rewrites only files carrying the @generated marker.
      --configure (greenfield only) also wires the project: tsconfig, babel/jest/eslint configs, app entry,
      package.json scripts, .gitignore, .env.example. It replaces config files only while they are still
      the untouched create-expo-app / RN CLI template, and removes the template's demo App.tsx.
  scaffold.py mark PROJECT PHASE
      Record a finished phase in .rn-architect/state.json and print the next phase.
  scaffold.py native BLUEPRINT PROJECT
      After installing packages, and again after adding the Firebase files: React Native Firebase wiring.
      Expo: app.json config plugins (on only when both files exist). CLI: Podfile, AppDelegate, Gradle.
  scaffold.py status PROJECT
      Print finished phases and the next one; Figma modes also print components progress. Changes nothing.
  scaffold.py screens PROJECT
      Figma modes: list screens by name with design status, Figma frame and progress, for the user to choose from.
  scaffold.py select PROJECT NAME... | --all [--authorise-inferred]
      Record the user's choice of screens to build (names as `screens` shows them; --all = every complete frame).
  scaffold.py implemented PROJECT NAME...
      Mark finished screens `ui: implemented` (refused while the file is still the generated placeholder).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
from blueprint import (  # noqa: E402
    FLOWS,
    MARK_MD,
    MARK_TS,
    build_layout,
    check_blueprint,
    entry_screen,
    expo_route_file,
    kebab,
    leaves_with_chain,
    nav_kinds,
    params_of,
    route_name,
    screens_in,
    unplaced_screens,
    uses_firebase,
)
import components  # noqa: E402
from navgen import expo_push_call, expo_router_base, gen_expo_router, gen_jest_setup, gen_react_navigation, rn_navigate_call  # noqa: E402

SKILL_ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = SKILL_ROOT / "assets" / "templates"
PHASES = ["inspect", "blueprint", "decide", "design", "project", "generate", "components", "docs", "validate"]
FIGMA_ONLY_PHASES = ("design", "components")
STATE_DIR = ".rn-architect"

# Template files that --configure may replace, keyed by a signature of the untouched stock file.
STOCK_SIGNATURES = {
    "jest.config.js": ("preset:", 200),
    "babel.config.js": ("module:@react-native/babel-preset", 200),
    "metro.config.js": ("const config = {};", 400),
}
# Stock legacy configs that --configure removes: ESLint 9 reads eslint.config.js only.
STOCK_LEGACY_FILES = {".eslintrc.js": ("extends: '@react-native'", 200)}
STOCK_DEMO_FILES = {
    "App.tsx": ("NewAppScreen", "Open up App.tsx"),
    "__tests__/App.test.tsx": ("import App from '../App'",),
}


# ---------------------------------------------------------------- file writing

class Writer:
    def __init__(self, root: Path, refresh: bool) -> None:
        self.root, self.refresh = root, refresh
        self.created: list[str] = []
        self.updated: list[str] = []
        self.skipped: list[str] = []
        self.removed: list[str] = []
        self.written: set[str] = set()

    def put(self, rel: str, content: str, generated: bool = False) -> None:
        self.written.add(rel)
        path = self.root / rel
        if path.exists():
            if path.read_text(encoding="utf-8", errors="replace") == content:
                return
            if self.refresh and generated and "@generated" in path.read_text(encoding="utf-8", errors="replace"):
                if path.read_text(encoding="utf-8") != content:
                    path.write_text(content, encoding="utf-8")
                    self.updated.append(rel)
            else:
                self.skipped.append(rel)
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        self.created.append(rel)


    def prune(self, folders: list[str]) -> None:
        """--refresh only: delete generated files in `folders` that this run no longer writes (a screen or
        layout item was removed or moved). Hand-edited files lose the marker and are never touched."""
        if not self.refresh:
            return
        for folder in folders:
            base = self.root / folder
            if not base.is_dir():
                continue
            for path in sorted(base.rglob("*.ts*"), reverse=True):
                rel = path.relative_to(self.root).as_posix()
                if rel not in self.written and path.read_text(encoding="utf-8", errors="replace").startswith(MARK_TS):
                    path.unlink()
                    self.removed.append(rel)
            for folder_path in sorted((d for d in base.rglob("*") if d.is_dir()), reverse=True):
                if not any(folder_path.iterdir()):
                    folder_path.rmdir()


NOOP_MARKER = "@rn-architect:monitoring-noop"


def template_parts(bp: dict) -> list[Path]:
    parts = ["common", f"runtime-{bp['runtime']}", f"nav-{bp['navigation']}"]
    parts += ["monitoring-firebase", f"firebase-{bp['runtime']}"] if uses_firebase(bp) else ["monitoring-noop"]
    return [TEMPLATES / p for p in parts]


def copy_templates(bp: dict, w: Writer) -> None:
    for base in template_parts(bp):
        if not base.is_dir():
            continue
        for file in sorted(p for p in base.rglob("*") if p.is_file()):
            rel, content = file.relative_to(base).as_posix(), file.read_text(encoding="utf-8")
            dest = w.root / rel
            # Firebase chosen after a no-Firebase setup: the untouched no-op monitoring files give way to the real ones.
            if uses_firebase(bp) and dest.is_file() and NOOP_MARKER in dest.read_text(encoding="utf-8", errors="replace"):
                dest.write_text(content, encoding="utf-8")
                w.written.add(rel)
                w.updated.append(rel)
                continue
            w.put(rel, content)


# ---------------------------------------------------------------- features and screens

def gen_features(bp: dict, w: Writer) -> None:
    for feature in bp["features"]:
        members = [s for s in bp["screens"] if s["feature"] == feature["id"]]
        if not members:
            continue
        for s in members:
            c = s["component"]
            reqs = ", ".join(s.get("req", [])) or "no BRD requirement (see docs/ASSUMPTIONS.md)"
            todo = (
                "Implement from the Figma frame (tokens -> common -> feature components -> this screen)."
                if s.get("design") == "figma-designed"
                else "Implement UI when an approved design is available."
            )
            params = params_of(s)
            if params:
                fields = "; ".join(f"{n}{'?' if o else ''}: {t}" for n, t, o in params)
                props_type = f"export type {c}Props = {{ {fields} }};\n\n"
                signature = f"(_props: {c}Props)"
            else:
                props_type, signature = "", "()"
            w.put(
                f"src/features/{feature['id']}/screens/{c}.tsx",
                f"/**\n * Screen: {s['id']} | Source: {reqs}\n * Design status: {s.get('design', 'not-provided')}\n */\n"
                f"{props_type}export const {c} = {signature} => {{\n  // TODO: {todo}\n  return null;\n}};\n",
            )
        exports = ""
        for s in members:
            names = s["component"] + (f", type {s['component']}Props" if params_of(s) else "")
            exports += f"export {{ {names} }} from './screens/{s['component']}';\n"
        w.put(f"src/features/{feature['id']}/index.ts", f"{MARK_TS}\n{exports}", generated=True)


# ---------------------------------------------------------------- docs

def md_table(header: list[str], rows: list[list[str]]) -> str:
    cell = lambda v: str(v).replace("|", "\\|")  # noqa: E731
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


DRAWER_NATIVE = ["react-native-gesture-handler", "react-native-reanimated", "react-native-worklets"]


def layout_packages(bp: dict, kind: str) -> list[str]:
    if bp["navigation"] == "expo-router":  # expo-router ships its own tabs/drawer navigators
        return DRAWER_NATIVE if kind == "drawer" else []
    return {"tabs": ["@react-navigation/bottom-tabs"], "drawer": ["@react-navigation/drawer", *DRAWER_NATIVE]}[kind]


def nav_packages(bp: dict) -> list[str]:
    if bp["navigation"] == "expo-router":
        packages = ["expo-router", "expo-linking", "expo-constants"]
    else:
        packages = ["@react-navigation/native", "@react-navigation/native-stack"]
    for kind in sorted(nav_kinds(bp)):
        packages += layout_packages(bp, kind)
    return packages


def unused_layout_packages(bp: dict, deps: dict) -> list[str]:
    """Navigation packages installed that the current router and layout do not use."""
    candidates = {"@react-navigation/bottom-tabs", "@react-navigation/drawer", *DRAWER_NATIVE}
    if bp["navigation"] == "expo-router":  # React Navigation is bundled inside expo-router
        candidates |= {"@react-navigation/native", "@react-navigation/native-stack"}
    needed = set(nav_packages(bp))
    return sorted(p for p in candidates if p in deps and p not in needed)


def dependency_rows(bp: dict) -> list[list[str]]:
    expo = bp["runtime"] == "expo"
    kinds = nav_kinds(bp)
    nav_why = "Navigation: typed native stack, auth/app flows" + (f", {' + '.join(sorted(kinds))} from the BRD" if kinds else "")
    rows = [
        [", ".join(nav_packages(bp)), nav_why],
        ["react-native-screens, react-native-safe-area-context", "Native screen containers, safe-area insets"],
        ["axios", "HTTP: interceptors for auth header, single-flight token refresh, error normalisation"],
        ["@tanstack/react-query", "Server state: caching, retries, refetch on foreground"],
        ["zustand", "Client state: small stores without providers (session store)"],
        ["expo-secure-store" if expo else "react-native-keychain", "Tokens in Keychain/Keystore (this device only)"],
        ["react-native-toast-message", "Toasts behind `core/feedback/toast` (swappable)"],
        ["jest-expo, jest, @testing-library/react-native" if expo
         else "@testing-library/react-native, babel-plugin-module-resolver", "Tests" + ("" if expo else "; `@/` alias at runtime")],
    ]
    if uses_firebase(bp):
        rows.insert(-1, ["@react-native-firebase/app, crashlytics, analytics", "Crash reporting and analytics behind `core/monitoring` (swappable)"])
    if expo and uses_firebase(bp):
        rows.insert(-1, ["expo-build-properties", "iOS dynamic frameworks, required by React Native Firebase (Firebase iOS SDK via SPM)"])
    if expo:
        rows.insert(-1, ["expo-system-ui", "Applies `userInterfaceStyle` on Android (native alerts, keyboard, root background)"])
        rows.append(["eslint 9, eslint-config-expo (flat config)", "Lint + layer boundaries"])
    else:
        rows.append(["eslint 9, @react-native/eslint-config (flat config), prettier 3", "Lint + layer boundaries, formatting"])
    return rows


def nav_tree_lines(bp: dict) -> list[str]:
    lines: list[str] = []
    for flow in FLOWS:
        if not screens_in(bp, flow):
            continue
        lines.append(f"- **{flow}** flow: native stack")
        layout = build_layout(bp, flow)
        if layout:
            for chain, leaf in leaves_with_chain(layout):
                path = " > ".join(f"{c.kind} '{c.label or c.flow}'" if not c.root else c.kind for c in chain)
                lines.append(f"  - {path} > '{leaf.label}': {', '.join(route_name(x) for x in leaf.screens)}")
        rest = [route_name(x) for x in unplaced_screens(bp, flow)]
        if rest:
            lines.append(f"  - pushed on the stack{' (above the ' + layout.kind + ')' if layout else ''}: {', '.join(rest)}")
    return lines


def gen_architecture(bp: dict, w: Writer, project: Path) -> None:
    expo = bp["runtime"] == "expo"
    router = bp["navigation"] == "expo-router"
    runtime = "Expo (managed, CNG)" if expo else "React Native CLI (bare)"
    router_name = "Expo Router (file-based)" if router else "React Navigation"
    routes_dir = expo_router_base(project) if router else "src/navigation"
    feats = [[f["id"], f.get("name", f["id"]), ", ".join(s["component"] for s in bp["screens"] if s["feature"] == f["id"]) or "-"]
             for f in bp["features"]]
    if router:
        app_line = "  app/          routes only: thin files that adapt params and render feature screens"
    else:
        app_line = ("  app/          App.tsx root (providers + themed NavigationContainer + screen tracking)\n"
                    "  navigation/   types.ts (typed param lists), RootNavigator.tsx (stacks/tabs/drawer)")
    layout = "\n".join([
        "src/",
        app_line,
        "  core/         app-wide infrastructure (below); knows nothing about features",
        "  shared/       feature-agnostic UI/hooks/utils, created on the second real use",
        "  features/<f>/ screens/ components/ hooks/ api/ state/ + index.ts (public API)",
    ])
    app_screens = screens_in(bp, "app")
    app_layout = build_layout(bp, "app")
    in_layout = {s["id"] for _, leaf in leaves_with_chain(app_layout) for s in leaf.screens} if app_layout else set()
    with_params = [s for s in app_screens if params_of(s)] or app_screens
    examples = [s for s in (next((s for s in with_params if s["id"] in in_layout), None),
                            next((s for s in with_params if s["id"] not in in_layout), None)) if s] or app_screens[:1]
    if router:
        calls = "; ".join(f"`{expo_push_call(s)}`" for s in examples)
        nav_how = f"`const router = useRouter()` from `expo-router` (typed routes: `npm run typecheck` regenerates them and rejects unknown hrefs), e.g. {calls}"
    else:
        calls = "; ".join(f"`{rn_navigate_call(bp, s)}`" for s in examples)
        nav_how = ("`const navigation = useNavigation()` from `@react-navigation/native`, typed globally by `RootParamList` "
                   f"in `navigation/types.ts`; screens inside tabs/drawer use the nested form, e.g. {calls}")
    env_note = ("`EXPO_PUBLIC_*` vars in `.env` (see `.env.example`), read only via `core/config/env.ts`"
                if expo else "per-environment values in `core/config/env.ts` (public, no secrets)")
    firebase_files = ("`GoogleService-Info.plist` and `google-services.json` in the project root (set `ios.bundleIdentifier` and "
                      "`android.package` in app.json first; the files are issued for those ids)"
                      if expo else "`google-services.json` in `android/app/`, `GoogleService-Info.plist` added to the Xcode target")
    if uses_firebase(bp):
        monitoring_section = f"""## Crash reporting and analytics (Firebase)

Add {firebase_files}. Until then monitoring is a silent no-op, so the app still runs. Call `identifyUser(id)` after
login with an opaque id (never email/phone); screen views are tracked automatically as route names/patterns;
custom events via `analytics.track('snake_case_name', params)` with no personal data. `firebase.json` turns off Firebase's
automatic screen reporting (no duplicates). Analytics stays off until `initMonitoring()` enables it in release builds;
Crashlytics collects in release builds from the first launch (debug builds never). Consent (GDPR/ATT): store the
user's choice in a plain preference and call `initMonitoring(choice === 'granted')` on every launch (it overrides the
last launch); on a new grant also call `crashReporter.setEnabled(true)` / `analytics.setEnabled(true)`. Crashlytics
applies that from the next launch, so also set `"crashlytics_auto_collection_enabled": false` in `firebase.json`.
{'Requires a development build (not Expo Go). `app.config.js` adds the Firebase config plugins once both files exist: add them, then `npx expo prebuild --clean` (or `npx expo run:ios` / `run:android`). Development builds log a warning while Firebase is not configured.' if expo else 'The native wiring (Podfile dynamic frameworks, guarded `FirebaseApp.configure()`, Gradle plugins applied when `google-services.json` exists) was applied at setup: add the files, then `cd ios && bundle exec pod install`. Development builds log a warning while Firebase is not configured.'}"""
    else:
        monitoring_section = """## Crash reporting and analytics (not set up)

Firebase was declined at setup. `core/monitoring` keeps the full API (`crashReporter`, `analytics`, `identifyUser`,
`initMonitoring`) as no-ops, so ErrorBoundary, the logger and screen tracking already call it; errors still reach the
logger. Add a vendor later without touching call sites: implement the methods in `core/monitoring/`, or for Firebase
set `"firebase": true` in `.rn-architect/blueprint.json`, run `scaffold.py generate --refresh` (it replaces the
untouched no-op files) and the install lines it prints."""
    text = f"""# Architecture: {bp['app']['name']}

Generated foundation: {runtime}, {router_name}, TypeScript strict. Design mode: `{bp['mode']}`.
Feature-first modular monolith. One app, one navigation system, no extra layers until a real need appears.

## Layout

```text
{layout}
```

## Layer rules (ESLint `eslint.boundaries.js` + `validate_project.py`)

- `core`, `shared` never import `features`, `navigation`, `app`.
- A feature imports other features only through their `index.ts`; relative imports inside a feature.
- Screens receive route params as typed props (adapted in `{routes_dir}`) and never import `app`/`navigation`.
- Screens navigate with the router library's hook: {nav_how}.
- Raw HTTP (axios) only inside `core/api`; features call `apiClient`.

## Navigation

{chr(10).join(nav_tree_lines(bp))}

Tabs/drawer exist only where the BRD or design shows them; item labels come from the BRD, icons only from a design.

## Core modules

| Module | Responsibility |
|---|---|
| `core/config/env.ts` | Typed config: {env_note}; `apiUrl`, `authRefreshPath` |
| `core/api/httpClient.ts` | axios instance: bearer token, 15 s timeout, 401 -> one shared refresh -> one retry, `ApiError` normalisation |
| `core/api/tokenRefresh.ts` | `POST authRefreshPath {{ refreshToken }}` -> new tokens (adjust `parseTokens` to the API contract) |
| `core/api/apiClient.ts` | The single client instance wired to config and session |
| `core/api/queryClient.ts` | TanStack Query: retry transient errors only, foreground refetch, error toast for failed mutations |
| `core/session/sessionStore.ts` | Zustand session (`unknown -> signedOut/signedIn`), access + refresh token in secure storage |
| `core/storage/secureStorage.ts` | Keychain/Keystore, readable after first unlock (background launches work), this device only |
| `core/monitoring/` | `crashReporter`, `analytics`, `identifyUser` ({'Firebase; collection off in dev; never throws' if uses_firebase(bp) else 'no-op: no vendor chosen; same API for a later one'}) |
| `core/errors/` | `ErrorBoundary` (render crashes, reported to Crashlytics) and global handler (logs uncaught errors, which Crashlytics' own handler reports; reports release-build unhandled promise rejections) |
| `core/feedback/toast.ts` | `showToast` / `showErrorToast`; host mounted once in AppProviders |
| `core/logging/logger.ts` | Levelled logger with key redaction; warnings/errors become crash breadcrumbs |
| `core/theme/` | Light/dark palettes (`palettes.ts`), `useTheme`/`makeStyles`, `APPEARANCE`, tokens, `hs/vs/ms` |
| `core/providers/AppProviders.tsx` | ErrorBoundary > SafeArea > QueryClient + StatusBar + Toast host; session, monitoring, error handler |

## Data flow and state

Screen -> feature hook (`useQuery`/`useMutation`) -> `features/<f>/api/*.ts` (endpoint functions on `apiClient`) -> backend.
- Server data lives in TanStack Query only; never copy it into Zustand.
- Client state: component state first; a feature Zustand store in `features/<f>/state/` for cross-screen state.
  Non-sensitive data that must survive restarts: add a storage engine (MMKV or AsyncStorage) and Zustand `persist` then.
- Errors: the API layer throws `ApiError`; UI shows `getErrorMessage`/`showErrorToast`, never raw messages.
  Mutations toast automatically; pass `meta: {{ silent: true }}` when the screen renders the error itself.

## Auth and token refresh

Login (auth feature) calls `signIn({{ accessToken, refreshToken }})`. Every request carries the access token unless
`skipAuth: true` (login/public endpoints). On 401 the client refreshes once (concurrent requests wait for the same refresh),
retries once with the new token. It signs out (error kind `session`) only when the server refuses the refresh (400/401/403)
or the retry is still 401; offline, timeouts and 5xx keep the session. A 401 on a request sent without a token is a
plain error; a late 401 from an earlier session (sign-out or user switch mid-request) is dropped as `cancelled`,
never retried with the new user's token, and cancelled mutations do not toast. Tokens are cached in memory (keychain writes are best-effort); a refresh started in an earlier session
(sign-out, or another user signed in) is discarded, never saved over the current one.

## Theme (light/dark)

Follows the OS setting; no in-app toggle. Use `makeStyles(({{ colors, spacing }}) => ...)` or `useTheme()`; never raw hex.
To ship one palette set `APPEARANCE` in `core/theme/appearance.ts` to `'light'` or `'dark'` and pin the native setting
({'app.json `userInterfaceStyle`; `expo-system-ui` applies it on Android' if expo else 'iOS `UIUserInterfaceStyle`, Android `AppTheme` parent'}).
Navigation (headers, tab bar, drawer), the status bar and toasts follow the active palette.

## Assets and SVG

`.svg` files import as components (`react-native-svg` + `react-native-svg-transformer` in `metro.config.js`;
typed by `src/types/svg.d.ts`; Jest maps them to `jest/svgMock.tsx`):
`import CartIcon from '@/assets/icons/cart.svg'` then `<CartIcon width={{ms(24)}} height={{ms(24)}} color={{colors.text.primary}} />`.
- `src/assets/icons/` (kebab-case `.svg`), `src/assets/illustrations/` (`.svg`), `src/assets/images/` (PNG/JPG with
  `@2x`/`@3x`). An asset used by one feature only may live in `features/<f>/assets/`. Create a folder with its first file.
- `color` themes an icon only where its fill/stroke is `currentColor`; multi-colour artwork keeps its own colours.
- Remote or API-supplied SVGs: `SvgUri` / `SvgXml` from `react-native-svg`, never downloaded into the app.

## Fonts

One place: `core/theme/fonts.ts`. `FONT_FAMILIES` maps `regular|medium|semibold|bold` to a family; `undefined` = system
font (the default until a design supplies fonts). Styles use `typography.weight.<w>` (or `fontStyle(w)`) plus
`typography.size.*`, never a raw `fontFamily`/`fontWeight`: a custom family carries its weight (Android ignores `fontWeight` for it).
Adding a font: files in `src/assets/fonts/`, one per weight, file name = PostScript name (`Inter-SemiBold.ttf`; iOS
resolves the PostScript name, Android the file name), then set `FONT_FAMILIES`
{"and register each file in `core/theme/fontAssets.ts`. `useAppFonts` loads them (expo-font) and AppProviders renders the app only once they are ready; a failed load is logged and falls back to the system font." if expo else "and run `npm run fonts:link` (react-native-asset, paths from `react-native.config.js`), then rebuild: fonts are native, ready at launch. Remove a font: delete the file and run `npm run fonts:link` again."}

Launch: while the stored session is read (one keychain read) the navigator renders nothing over the native splash/window
background. Add a splash-screen library only if a design defines a branded launch.

{monitoring_section}

## Recipes

- **Endpoint**: add `features/<f>/api/<resource>.ts` with `(await apiClient.get<T>('/path')).data`; validate the response
  at that boundary; wrap it in a `use<Resource>Query` hook in `features/<f>/hooks/`. Endpoints come from the API contract.
- **Screen**: with the rn-project-architect skill, add it to `.rn-architect/blueprint.json` (and to `layout` if it is a
  tab/drawer item) and run its `scripts/scaffold.py generate .rn-architect/blueprint.json . --refresh`. By hand: add the
  screen in `features/<f>/screens/`, its route ({'an Expo Router file (see NAVIGATION_MAP)' if expo else 'a `RootParamList` entry and a `<Stack.Screen>`'}) and update `docs/NAVIGATION_MAP.md`.
- **Shared component**: promote to `shared/components` on the second real use, not before (with a Figma design,
  a pattern the design repeats across frames counts as that use).

## Features

{md_table(['Feature', 'Name', 'Screens'], feats)}

## Dependencies

{md_table(['Package', 'Why'], dependency_rows(bp))}

## Quality gates

`npm run typecheck`, `npm run lint`, `npm test` (CI: `.github/workflows/ci.yml`), `validate_project.py`.
Tests cover the API client and refresh, monitoring, theme, error handling, session, providers and navigation.

## Security

No secrets in the client bundle; tokens only in secure storage; logger redacts sensitive keys and breadcrumbs carry no
context; route guards are UX, not authorization; request only permissions the BRD justifies. iOS keeps Keychain items after
uninstall: if a reinstall must start signed out, clear the session on first launch once a non-secure store exists.

## Deliberately not included (add when needed)

Non-sensitive persistence (MMKV/AsyncStorage), i18n, forms (React Hook Form + Zod when the first form lands),
offline/online manager (NetInfo), feature flags, in-app theme toggle. Each needs a concrete requirement first.
"""
    w.put("ARCHITECTURE.md", text)
    # ARCHITECTURE.md is never overwritten (teams edit it); a Firebase switch swaps only its monitoring section.
    arch, noop_heading = project / "ARCHITECTURE.md", "## Crash reporting and analytics (not set up)"
    current = arch.read_text(encoding="utf-8") if arch.is_file() else ""
    if uses_firebase(bp) and noop_heading in current and "## Recipes" in current:
        start = current.index(noop_heading)
        end = current.index("## Recipes", start)
        arch.write_text(current[:start] + monitoring_section + "\n\n" + current[end:], encoding="utf-8")
        w.updated.append("ARCHITECTURE.md (monitoring section)")


def gen_readme(bp: dict, w: Writer) -> None:
    expo = bp["runtime"] == "expo"
    firebase = uses_firebase(bp)
    run = ("npx expo run:ios / npx expo run:android   # development build (Firebase needs native code, not Expo Go)"
           if expo and firebase else "npx expo start          # Expo Go or a development build" if expo
           else "npm start\nnpm run ios             # cd ios && bundle exec pod install first\nnpm run android")
    expo_firebase = ("\n# before the first build: set ios.bundleIdentifier and android.package in app.json,\n"
                     "# then add GoogleService-Info.plist and google-services.json (Firebase) in the project root;\n"
                     "# app.config.js turns Firebase on when both exist (rebuild: npx expo prebuild --clean)")
    cli_firebase = "\n# Firebase: android/app/google-services.json and GoogleService-Info.plist added to the Xcode target"
    env = ("cp .env.example .env    # set EXPO_PUBLIC_API_URL / EXPO_PUBLIC_AUTH_REFRESH_PATH from the API contract"
           + (expo_firebase if firebase else "") if expo
           else "# set apiUrl / authRefreshPath in src/core/config/env.ts from the API contract"
                + (cli_firebase if firebase else ""))
    w.put("README.md", f"""# {bp['app']['name']}

React Native app foundation generated from the BRD{' and Figma' if bp['mode'] != 'brd-only' else ''}.
Read [ARCHITECTURE.md](ARCHITECTURE.md) before adding code.

## Setup

```bash
npm install
{env}
{run}
```

## Scripts

| Command | Purpose |
|---|---|
| `npm run typecheck` | TypeScript strict check |
| `npm run lint` | ESLint incl. layer boundaries |
| `npm test` | Jest + React Native Testing Library |

## Docs

- [Architecture](ARCHITECTURE.md)
- [Screen inventory](docs/SCREEN_INVENTORY.md), [Navigation map](docs/NAVIGATION_MAP.md)
- [Requirement traceability](docs/REQUIREMENT_TRACEABILITY.md), [Assumptions](docs/ASSUMPTIONS.md)

Status: generated foundation. {'Screens are placeholders until a design is approved.' if bp['mode'] == 'brd-only' else 'See DESIGN_SYSTEM.md for design coverage.'}
""")


def gen_docs(bp: dict, w: Writer, project: Path) -> None:
    screens = bp["screens"]
    inv = [
        [s["id"], s["component"], s["feature"], s["flow"], ", ".join(s.get("roles", [])) or "-",
         ", ".join(s.get("req", [])) or "-", s.get("design", "not-provided"), s.get("ui", "placeholder")]
        for s in screens
    ]
    w.put(
        "docs/SCREEN_INVENTORY.md",
        f"{MARK_MD}\n# Screen Inventory ({bp['mode']})\n\n"
        + md_table(["ID", "Component", "Feature", "Flow", "Roles", "Requirements", "Design", "UI"], inv) + "\n",
        generated=True,
    )

    kinds = sorted(nav_kinds(bp))
    chrome = (" + ".join(kinds) + " (labels only) over native stacks") if kinds else "Native stacks"
    nav = [f"{MARK_MD}\n# Navigation Map\n\nRuntime: {bp['runtime']} | Router: {bp['navigation']} | {chrome}, stack headers off.\n",
           "\n".join(nav_tree_lines(bp)) + "\n"]
    for flow in FLOWS:
        evidence = ((bp.get("layout") or {}).get(flow) or {}).get("evidence")
        if evidence:
            nav.append(f"Layout evidence ({flow}): {evidence}\n")
    for flow in FLOWS:
        flow_screens = screens_in(bp, flow)
        if not flow_screens:
            continue
        entry = entry_screen(bp, flow)
        rows = [
            [(expo_route_file(bp, s)[:-4] if bp["navigation"] == "expo-router" else route_name(s))
             + (" (initial)" if s is entry else ""), s["id"],
             ", ".join(f"{k}: {v}" for k, v in (s.get("params") or {}).items()) or "-",
             ", ".join(s.get("roles", [])) or "-"]
            for s in flow_screens
        ]
        nav.append(f"## {flow} flow\n\n" + md_table(["Route", "Screen", "Params", "Roles"], rows) + "\n")
    trans = [[t["from"], t["to"], t.get("evidence", "inferred")] for t in bp.get("transitions", [])]
    if trans:
        nav.append("## Transitions\n\n" + md_table(["From", "To", "Evidence"], trans) + "\n")
    nav.append("Route guards are client-side UX only, not authorization.\n")
    w.put("docs/NAVIGATION_MAP.md", "\n".join(nav), generated=True)

    trace = []
    for r in bp.get("requirements", []):
        mapped = [s for s in screens if r["id"] in s.get("req", [])]
        trace.append([
            r["id"], r.get("text", ""), ", ".join(sorted({s["feature"] for s in mapped})) or "-",
            ", ".join(s["id"] for s in mapped) or "-", r.get("status", "scaffolded"),
        ])
    w.put(
        "docs/REQUIREMENT_TRACEABILITY.md",
        f"{MARK_MD}\n# Requirement Traceability\n\n"
        + md_table(["Req", "Text", "Features", "Screens", "Status"], trace)
        + "\n\nA screen existing does not mean its workflow is implemented. Endpoint work needs an API contract.\n",
        generated=True,
    )

    parts = [f"{MARK_MD}\n# Assumptions and Open Items\n"]
    for title, key in (("Assumptions", "assumptions"), ("Open questions", "open_questions"), ("Conflicts", "conflicts")):
        items = bp.get(key, [])
        parts.append(f"## {title}\n\n" + ("\n".join(f"- {i}" for i in items) if items else "- none") + "\n")
    if bp["mode"] == "brd-only":
        parts.append("## Design status\n\n- No design source: UI not designed; tokens in `src/core/theme/tokens.ts` are provisional.\n")
    w.put("docs/ASSUMPTIONS.md", "\n".join(parts), generated=True)

    gen_architecture(bp, w, project)
    gen_readme(bp, w)


# ---------------------------------------------------------------- --configure (greenfield)

def strip_jsonc(raw: str) -> str:
    raw = re.sub(r'("(?:\\.|[^"\\])*")|/\*[\s\S]*?\*/|//[^\n]*', lambda m: m.group(1) or "", raw)
    return re.sub(r",(\s*[}\]])", r"\1", raw)


def is_stock(path: Path, markers: tuple[str, ...], max_len: int | None = None) -> bool:
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8", errors="replace")
    return any(m in text for m in markers) and (max_len is None or len(text) <= max_len)


def ensure_worklets_plugin(bp: dict, project: Path, notes: list[str]) -> None:
    """CLI + drawer: Reanimated needs the worklets Babel plugin, listed last (Expo's preset adds it itself).
    Runs on every generate, so a drawer added later is wired too."""
    babel = project / "babel.config.js"
    if bp["runtime"] != "cli" or "drawer" not in nav_kinds(bp) or not babel.is_file():
        return
    text = babel.read_text(encoding="utf-8")
    if "react-native-worklets/plugin" in text:
        return
    end = "],\n};"
    if not text.rstrip().endswith(end):
        notes.append("add 'react-native-worklets/plugin' as the LAST entry of babel.config.js plugins (drawer needs it)")
        return
    babel.write_text(text.rstrip()[: -len(end)].rstrip() + "\n    'react-native-worklets/plugin',\n  ],\n};\n", encoding="utf-8")
    notes.append("babel.config.js: added react-native-worklets/plugin (restart Metro with --reset-cache)")


def check_svg_config(project: Path, notes: list[str]) -> None:
    """SVG-as-component needs the Metro transformer and a Jest mapping. Existing (non-stock) configs are never
    rewritten: report what to add instead."""
    metro, jest = project / "metro.config.js", project / "jest.config.js"
    if metro.is_file() and "react-native-svg-transformer" not in metro.read_text(encoding="utf-8"):
        notes.append("metro.config.js: add react-native-svg-transformer (babelTransformerPath; move 'svg' from assetExts "
                     "to sourceExts), see the skill's assets/templates/runtime-*/metro.config.js")
    if jest.is_file() and "svgMock" not in jest.read_text(encoding="utf-8"):
        notes.append("jest.config.js: map '\\\\.svg$' to '<rootDir>/jest/svgMock.tsx' as the FIRST moduleNameMapper entry")
    rn_config = project / "react-native.config.js"
    if (project / "ios").is_dir() and rn_config.is_file() and "assets/fonts" not in rn_config.read_text(encoding="utf-8"):
        notes.append("react-native.config.js: add assets: ['./src/assets/fonts/'] so `npm run fonts:link` links custom fonts")


def configure(bp: dict, project: Path, notes: list[str]) -> None:
    runtime, nav = bp["runtime"], bp["navigation"]

    # Replace stock config files with the foundation versions.
    for base in template_parts(bp):
        for rel, (marker, max_len) in STOCK_SIGNATURES.items():
            src, dest = base / rel, project / rel
            if src.is_file() and is_stock(dest, (marker,), max_len) and dest.read_text(encoding="utf-8") != src.read_text(encoding="utf-8"):
                shutil.copyfile(src, dest)
                notes.append(f"replaced stock {rel}")

    for rel, (marker, max_len) in STOCK_LEGACY_FILES.items():
        if (project / "eslint.config.js").is_file() and is_stock(project / rel, (marker,), max_len):
            (project / rel).unlink()
            notes.append(f"removed legacy {rel} (eslint.config.js replaces it)")

    # Template demo files are superseded by src/app.
    for rel, markers in STOCK_DEMO_FILES.items():
        if is_stock(project / rel, markers):
            (project / rel).unlink()
            notes.append(f"removed template demo {rel}")
    tests_dir = project / "__tests__"
    if tests_dir.is_dir() and not any(tests_dir.iterdir()):
        tests_dir.rmdir()

    # App entry.
    pkg_path = project / "package.json"
    pkg = json.loads(pkg_path.read_text(encoding="utf-8")) if pkg_path.exists() else {}
    if nav == "expo-router":
        pkg["main"] = "expo-router/entry"
        if is_stock(project / "index.ts", ("registerRootComponent(App)",)):
            (project / "index.ts").unlink()
    elif runtime == "expo":
        (project / "index.ts").write_text(
            "import { registerRootComponent } from 'expo';\n\nimport { App } from './src/app/App';\n\nregisterRootComponent(App);\n",
            encoding="utf-8",
        )
        pkg["main"] = "index.ts"
    else:
        (project / "index.js").write_text(
            "import { AppRegistry } from 'react-native';\n\nimport { name as appName } from './app.json';\n"
            "import { App } from './src/app/App';\n\nAppRegistry.registerComponent(appName, () => App);\n",
            encoding="utf-8",
        )

    scripts = pkg.setdefault("scripts", {})
    if not (project / "App.tsx").exists():
        pkg.get("dependencies", {}).pop("@react-native/new-app-screen", None)  # only the template demo used it
    if runtime == "expo":
        pkg.get("dependencies", {}).pop("expo-status-bar", None)  # only the template demo used it (AppProviders uses RN's)
    if runtime == "expo" and "react-native-web" not in pkg.get("dependencies", {}):
        scripts.pop("web", None)  # mobile-only foundation; `npx expo install react-native-web` to add web
    # Expo Router typed routes live in .expo/types, generated by the dev server; generate them first so tsc checks hrefs.
    typecheck = "expo customize tsconfig.json && tsc --noEmit" if bp["navigation"] == "expo-router" else "tsc --noEmit"
    scripts.setdefault("typecheck", typecheck)
    scripts.setdefault("lint", "eslint .")
    scripts.setdefault("test", "jest")
    if runtime == "cli":
        scripts.setdefault("fonts:link", "react-native-asset")  # copies src/assets/fonts into ios/ and android/
    if pkg:
        pkg_path.write_text(json.dumps(pkg, indent=2) + "\n", encoding="utf-8")

    app_json = project / "app.json"
    if runtime == "expo" and app_json.is_file():
        configure_expo_app_json(bp, app_json, project, notes)

    # TypeScript: strict + `@/` alias.
    ts_path = project / "tsconfig.json"
    alias = ["./src/*"]
    if ts_path.exists():
        try:
            data = json.loads(strip_jsonc(ts_path.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            data = None
            notes.append("tsconfig.json not parsed: set compilerOptions.strict=true and paths {'@/*': ['./src/*']} manually")
    else:
        base = "expo/tsconfig.base" if runtime == "expo" else "@react-native/typescript-config"
        data = {"extends": base, "include": ["**/*.ts", "**/*.tsx"]}
    if data is not None:
        opts = data.setdefault("compilerOptions", {})
        opts["strict"] = True
        opts.setdefault("paths", {}).setdefault("@/*", alias)
        if runtime == "expo":
            # TypeScript 6 no longer auto-includes @types/*; the RN CLI base config already lists jest.
            types = opts.setdefault("types", [])
            if "jest" not in types:
                types.append("jest")
            include = data.setdefault("include", ["**/*.ts", "**/*.tsx"])
            include += [p for p in (".expo/types/**/*.ts", "expo-env.d.ts") if p not in include]
        # design/ holds design inputs (a Figma Make web project among them): never type-checked as app code.
        exclude = data.setdefault("exclude", ["node_modules"])
        exclude += [p for p in ("node_modules", "design") if p not in exclude]
        ts_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    gi = project / ".gitignore"
    existing = gi.read_text(encoding="utf-8") if gi.exists() else ""
    missing = [l for l in (".env", ".env.*", "!.env.example", "coverage/") if l not in existing.splitlines()]
    if missing:
        gi.write_text(existing.rstrip("\n") + ("\n" if existing else "") + "\n".join(missing) + "\n", encoding="utf-8")

    if runtime == "expo" and not (project / ".env.example").exists():
        (project / ".env.example").write_text(
            "# Public client config only: every EXPO_PUBLIC_* value ships in the app. Never put secrets here.\n"
            "EXPO_PUBLIC_APP_ENV=development\nEXPO_PUBLIC_API_URL=\nEXPO_PUBLIC_AUTH_REFRESH_PATH=\n",
            encoding="utf-8",
        )
    readme = project / "README.md"
    if is_stock(readme, ("This is a new [**React Native**]",)):
        readme.unlink()  # regenerated by gen_readme on the same run


RNFB_PLUGINS = ("@react-native-firebase/app", "@react-native-firebase/crashlytics", "@react-native-firebase/analytics")
FIREBASE_FILES = {"ios": "GoogleService-Info.plist", "android": "google-services.json"}


def configure_expo_app_json(bp: dict, app_json: Path, project: Path, notes: list[str]) -> None:
    data = json.loads(app_json.read_text(encoding="utf-8"))
    expo = data.setdefault("expo", {})
    plugins = expo.setdefault("plugins", [])
    names = [p if isinstance(p, str) else p[0] for p in plugins]

    def add_plugin(entry: str | list) -> None:
        name = entry if isinstance(entry, str) else entry[0]
        if name not in names:
            plugins.append(entry)
            names.append(name)

    if bp["navigation"] == "expo-router":
        expo.setdefault("scheme", bp["app"].get("slug") or re.sub(r"[^a-z0-9]+", "-", bp["app"]["name"].lower()).strip("-"))
        add_plugin("expo-router")
        expo.setdefault("experiments", {})["typedRoutes"] = True
    expo["userInterfaceStyle"] = "automatic"  # light/dark follow the OS (core/theme/appearance.ts)
    app_json.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    if uses_firebase(bp):
        reconcile_expo_firebase(app_json, project, notes)


def reconcile_expo_firebase(app_json: Path, project: Path, notes: list[str]) -> None:
    """React Native Firebase config plugins fail prebuild without the Firebase files, and `expo install`
    registers them in app.json anyway. The generated app.config.js adds them (and googleServicesFile) only when both
    files exist, so app.json keeps none of them. Idempotent."""
    data = json.loads(app_json.read_text(encoding="utf-8"))
    expo = data.setdefault("expo", {})
    plugins = [p for p in expo.setdefault("plugins", []) if (p if isinstance(p, str) else p[0]) not in RNFB_PLUGINS]
    missing = [file for file in FIREBASE_FILES.values() if not (project / file).is_file()]
    for platform in FIREBASE_FILES:
        expo.get(platform, {}).pop("googleServicesFile", None)
    # Dynamic frameworks on iOS: RN Firebase resolves the Firebase SDK through SPM, which fails with static linkage.
    # `expo install` may have added the plugin without options.
    build_props = next((i for i, p in enumerate(plugins) if (p if isinstance(p, str) else p[0]) == "expo-build-properties"), None)
    if build_props is None:
        plugins.append(["expo-build-properties", {}])
        build_props = len(plugins) - 1
    elif isinstance(plugins[build_props], str):
        plugins[build_props] = ["expo-build-properties", {}]
    plugins[build_props][1].setdefault("ios", {})["useFrameworks"] = "dynamic"
    expo["plugins"] = plugins
    app_json.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    if missing:
        notes.append(f"Firebase off until {' and '.join('./' + f for f in missing)} exist; app.config.js then turns it on "
                     "at the next `npx expo prebuild --clean` (monitoring is a no-op until then)")


def package_manager(project: Path) -> tuple[str, str]:
    if (project / "yarn.lock").exists():
        return "yarn add", "yarn add -D"
    if (project / "pnpm-lock.yaml").exists():
        return "pnpm add", "pnpm add -D"
    return "npm install", "npm install -D"


def install_hint(bp: dict, project: Path) -> list[str]:
    firebase = uses_firebase(bp)
    common = ["react-native-screens", "react-native-safe-area-context", "axios", "@tanstack/react-query", "zustand",
              "react-native-toast-message", "react-native-svg", *(RNFB_PLUGINS if firebase else ())]
    add, add_dev = package_manager(project)
    pkg_path = project / "package.json"
    pkg = json.loads(pkg_path.read_text(encoding="utf-8")) if pkg_path.exists() else {}
    # Dev tooling at the newest majors the RN/Expo toolchain supports (see references/quality.md, Dependency currency).
    # RNTL 14 renders with `test-renderer`, so react-test-renderer is no longer needed.
    tooling = ["eslint@^9", "jest@^30", "@types/jest@^30", "@testing-library/react-native@^14", "test-renderer",
               "react-native-svg-transformer"]
    if bp["runtime"] == "expo":
        # react-dom pins the web peer to the SDK's React; otherwise npm pulls a newer one (ERESOLVE).
        deps = nav_packages(bp) + common + ["expo-secure-store", *(["expo-build-properties"] if firebase else []),
                                            "expo-system-ui", "expo-font", "expo-asset", "react-dom"]
        # `expo install -- --save-dev` still saves SDK-mapped packages as dependencies: use the package manager,
        # pinned to the SDK major, then `npx expo install --fix` (also corrects template patch drift).
        expo_ver = pkg.get("dependencies", {}).get("expo", "")
        sdk = re.match(r"\D*(\d+)", expo_ver)
        pin = f"@~{sdk.group(1)}.0.0" if sdk else ""
        # expo-router peers on RNTL >= 14, which renders with `test-renderer` (no react-test-renderer needed).
        dev = [f"jest-expo{pin}", f"eslint-config-expo{pin}", *tooling]
        steps = [f"npx expo install {' '.join(deps)}", f"{add_dev} {' '.join(dev)}", "npx expo install --fix"]
        return [*steps, native_step(project)] if firebase else steps
    deps = nav_packages(bp) + common + ["react-native-keychain"]
    dev = [*tooling, "prettier@^3", "babel-plugin-module-resolver", "react-native-asset"]
    steps = [f"{add} {' '.join(deps)}", f"{add_dev} {' '.join(dev)}"]
    stale = [p for p in ("react-test-renderer", "@types/react-test-renderer") if p in pkg.get("devDependencies", {})]
    if stale:
        remove = add.replace("install", "uninstall").replace(" add", " remove")
        steps.append(f"{remove} {' '.join(stale)}")
    return [*steps, *([native_step(project)] if firebase else []), "cd ios && bundle exec pod install"]


def native_step(project: Path) -> str:
    """Firebase wiring; rerun after adding the Firebase files."""
    return f"python3 {Path(__file__).resolve()} native {project / STATE_DIR / 'blueprint.json'} {project}"


# ---------------------------------------------------------------- commands

def cmd_generate(args: argparse.Namespace) -> int:
    bp_path, project = Path(args.blueprint).resolve(), Path(args.project).resolve()
    try:
        bp = json.loads(bp_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot read blueprint: {exc}")
        return 1
    errors = check_blueprint(bp)
    if errors:
        print("FAIL: blueprint invalid\n" + "\n".join(f"- {e}" for e in errors))
        return 1
    if not project.is_dir():
        print(f"FAIL: project directory not found: {project}")
        return 1

    notes: list[str] = []
    if args.configure:
        configure(bp, project, notes)
    ensure_worklets_plugin(bp, project, notes)
    check_svg_config(project, notes)
    w = Writer(project, args.refresh)
    copy_templates(bp, w)
    gen_features(bp, w)
    gen_jest_setup(bp, w)
    if bp["navigation"] == "react-navigation":
        gen_react_navigation(bp, w)
    else:
        gen_expo_router(bp, w, project)
        base = expo_router_base(project)
        w.prune([f"{base}/({flow})" for flow in FLOWS])
    gen_docs(bp, w, project)

    dest = project / STATE_DIR / "blueprint.json"
    dest.parent.mkdir(exist_ok=True)
    if bp_path != dest:
        shutil.copyfile(bp_path, dest)
    mark(project, "generate")

    print(f"created {len(w.created)}, updated {len(w.updated)}, removed {len(w.removed)}, skipped {len(w.skipped)}")
    if w.removed:
        print("removed (generated, no longer in the blueprint): " + ", ".join(w.removed))
    if w.skipped and not args.refresh:
        print("skipped (already exist): " + ", ".join(w.skipped))
    for line in install_hint(bp, project):
        print(f"install: {line}")
    if not args.configure:
        print("entry: expo-router -> package.json main = expo-router/entry; react-navigation -> register `App` from src/app/App.tsx")
    pkg_path = project / "package.json"
    if pkg_path.is_file():
        pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
        installed = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
        readme = project / "README.md"
        if uses_firebase(bp) and readme.is_file() and "Firebase" not in readme.read_text(encoding="utf-8"):
            notes.append("README.md kept as is: add the Firebase setup steps (see ARCHITECTURE.md, Crash reporting and analytics)")
        if not uses_firebase(bp) and any(p in installed for p in RNFB_PLUGINS):
            notes.append("firebase: false: uninstall " + " ".join(p for p in RNFB_PLUGINS if p in installed)
                         + " (and remove firebase.json, app.config.js Firebase wiring) unless other code uses them")
        unused = unused_layout_packages(bp, installed)
        if unused:
            notes.append("no longer needed by the navigation layout (uninstall unless other code uses them): " + ", ".join(unused))
    for n in notes:
        print(f"note: {n}")
    return 0


# ---------------------------------------------------------------- native (CLI, after install)

PODFILE_FRAMEWORKS_NOTE = "# React Native Firebase resolves Firebase through SPM: dynamic frameworks only (no USE_FRAMEWORKS switch)."


def podfile_dynamic_frameworks(text: str) -> str:
    """One `use_frameworks! :linkage => :dynamic` in the app target; drops the stock USE_FRAMEWORKS env switch."""
    text = re.sub(r"linkage = ENV\['USE_FRAMEWORKS'\]\nif linkage != nil\n.*?\nend\n\n", "", text, count=1, flags=re.S)
    text = re.sub(r"  # React Native Firebase resolves Firebase through SPM[^\n]*\n  use_frameworks! :linkage => :dynamic\n", "", text)
    return re.sub(r"(\ntarget '[^']+' do\n)", lambda m: f"{m.group(1)}  {PODFILE_FRAMEWORKS_NOTE}\n  use_frameworks! :linkage => :dynamic\n",
                  text, count=1)


def patch(path: Path, marker: str, edit, notes: list[str]) -> None:
    """Apply `edit(text) -> text` once; `marker` proves it is already applied."""
    if not path.is_file():
        notes.append(f"skipped (missing): {path.name}")
        return
    text = path.read_text(encoding="utf-8")
    if marker in text:
        return
    new = edit(text)
    if new == text:
        notes.append(f"could not patch {path.name}: anchor not found, apply the React Native Firebase step by hand")
        return
    path.write_text(new, encoding="utf-8")
    notes.append(f"patched {path.parent.name}/{path.name}")


def cmd_native(args: argparse.Namespace) -> int:
    """React Native Firebase native wiring, idempotent; run after install and again after adding Firebase files.
    Expo: reconcile app.json config plugins. CLI: patch Podfile, AppDelegate and Gradle, with Gradle plugin
    versions read from the installed @react-native-firebase/app package (never from memory)."""
    project = Path(args.project).resolve()
    bp = json.loads(Path(args.blueprint).read_text(encoding="utf-8"))
    if not uses_firebase(bp):
        print('nothing to do: Firebase not chosen ("firebase": false in the blueprint)')
        return 0
    if bp.get("runtime") == "expo":
        notes: list[str] = []
        reconcile_expo_firebase(project / "app.json", project, notes)
        for n in notes:
            print(f"note: {n}")
        print("app.json: Firebase config plugins " + ("off" if notes else "on") + "; run `npx expo prebuild --clean` before a native build")
        return 0
    rnfb = project / "node_modules" / "@react-native-firebase" / "app" / "package.json"
    if not rnfb.is_file():
        print("FAIL: install the packages first (@react-native-firebase/app missing)")
        return 1
    versions = json.loads(rnfb.read_text(encoding="utf-8")).get("sdkVersions", {}).get("android", {})
    gms, crash = versions.get("gmsGoogleServicesGradle"), versions.get("firebaseCrashlyticsGradle")
    if not gms or not crash:
        print("FAIL: could not read Gradle plugin versions from @react-native-firebase/app sdkVersions")
        return 1
    notes: list[str] = []

    # Firebase iOS SDK 13+ ships only through SPM; RN Firebase then needs dynamic frameworks (rnfirebase.io/ios-spm).
    patch(project / "ios" / "Podfile", PODFILE_FRAMEWORKS_NOTE, podfile_dynamic_frameworks, notes)

    delegate = next(iter(sorted((project / "ios").glob("*/AppDelegate.swift"))), project / "ios" / "AppDelegate.swift")

    def add_firebase_configure(text: str) -> str:
        text = text.replace("import UIKit\n", "import FirebaseCore\nimport UIKit\n", 1)
        # Only configure when the plist is bundled, so the app still runs before Firebase is set up.
        guard = ('if Bundle.main.path(forResource: "GoogleService-Info", ofType: "plist") != nil {{\n'
                 "{i}  FirebaseApp.configure()\n{i}}}\n")
        single = re.compile(r"(-> Bool \{\n)(\s*)true\n")
        if single.search(text):
            return single.sub(lambda m: m.group(1) + m.group(2) + guard.format(i=m.group(2)) + m.group(2) + "return true\n", text, count=1)
        return re.sub(r"(didFinishLaunchingWithOptions[^{]*\{\n)(\s*)",
                      lambda m: m.group(1) + m.group(2) + guard.format(i=m.group(2)) + m.group(2), text, count=1)

    patch(delegate, "FirebaseApp.configure()", add_firebase_configure, notes)

    patch(project / "android" / "build.gradle", "com.google.gms:google-services", lambda t: re.sub(
        r'(\n(\s*)classpath\("com\.facebook\.react:react-native-gradle-plugin"\)\n)',
        lambda m: m.group(1) + f'{m.group(2)}classpath("com.google.gms:google-services:{gms}")\n'
                  f'{m.group(2)}classpath("com.google.firebase:firebase-crashlytics-gradle:{crash}")\n',
        t, count=1), notes)

    # Applied only when google-services.json exists, so the app builds before Firebase is set up.
    patch(project / "android" / "app" / "build.gradle", "com.google.gms.google-services", lambda t: t.replace(
        'apply plugin: "com.facebook.react"\n',
        'apply plugin: "com.facebook.react"\n'
        'if (file("google-services.json").exists()) {\n'
        '    apply plugin: "com.google.gms.google-services"\n'
        '    apply plugin: "com.google.firebase.crashlytics"\n'
        '}\n', 1), notes)

    for n in notes:
        print(f"note: {n}")
    print("next: cd ios && bundle exec pod install. Firebase files: android/app/google-services.json and "
          "GoogleService-Info.plist added to the Xcode app target (monitoring is a no-op until then).")
    return 0


def load_state(project: Path) -> dict:
    path = project / STATE_DIR / "state.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"done": []}


def next_phase(project: Path, state: dict) -> str | None:
    bp_path = project / STATE_DIR / "blueprint.json"
    mode = json.loads(bp_path.read_text(encoding="utf-8")).get("mode") if bp_path.exists() else None
    skip = FIGMA_ONLY_PHASES if mode == "brd-only" else ()
    return next((p for p in PHASES if p not in state["done"] and p not in skip), None)


def mark(project: Path, phase: str) -> str | None:
    path = project / STATE_DIR / "state.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    state = load_state(project)
    if phase not in state["done"]:
        state["done"].append(phase)
    path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    return next_phase(project, state)


def cmd_mark(args: argparse.Namespace) -> int:
    if args.phase not in PHASES:
        print(f"FAIL: phase must be one of {PHASES}")
        return 1
    if args.phase == "components":
        project = Path(args.project).resolve()
        if not components.selected_ids(load_state(project)):
            print("FAIL: no screens selected: `scaffold.py screens`, let the user choose, then `scaffold.py select`")
            return 1
        left = components.unfinished_for_mark(project)
        if left:
            print("FAIL: selected screens still placeholders: " + ", ".join(left))
            return 1
    nxt = mark(Path(args.project).resolve(), args.phase)
    print(f"next phase: {nxt or 'none (all done)'}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    state = load_state(project)
    print(f"done: {', '.join(state['done']) or 'none'}")
    nxt = next_phase(project, state)
    print(f"next phase: {nxt or 'none (all done)'}")
    bp_path = project / STATE_DIR / "blueprint.json"
    if bp_path.is_file() and "generate" in state["done"] and json.loads(bp_path.read_text(encoding="utf-8")).get("mode") != "brd-only":
        bp = json.loads(bp_path.read_text(encoding="utf-8"))
        components.print_progress(bp, state)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    gen = sub.add_parser("generate")
    gen.add_argument("blueprint")
    gen.add_argument("project")
    gen.add_argument("--configure", action="store_true")
    gen.add_argument("--refresh", action="store_true")
    gen.set_defaults(func=cmd_generate)
    mk = sub.add_parser("mark")
    mk.add_argument("project")
    mk.add_argument("phase")
    mk.set_defaults(func=cmd_mark)
    nat = sub.add_parser("native")
    nat.add_argument("blueprint")
    nat.add_argument("project")
    nat.set_defaults(func=cmd_native)
    scr = sub.add_parser("screens")
    scr.add_argument("project")
    scr.set_defaults(func=lambda a: components.cmd_screens(Path(a.project).resolve()))
    sel = sub.add_parser("select")
    sel.add_argument("project")
    sel.add_argument("names", nargs="*")
    sel.add_argument("--all", action="store_true", dest="select_all")
    sel.add_argument("--authorise-inferred", action="store_true")
    sel.set_defaults(func=lambda a: components.cmd_select(Path(a.project).resolve(), a.names, a.select_all, a.authorise_inferred))
    imp = sub.add_parser("implemented")
    imp.add_argument("project")
    imp.add_argument("names", nargs="+")
    imp.set_defaults(func=lambda a: components.cmd_implemented(Path(a.project).resolve(), a.names))
    st = sub.add_parser("status")
    st.add_argument("project")
    st.set_defaults(func=cmd_status)
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
