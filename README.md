# RN Project Architect (v3)

Agent skill that turns a BRD (and optional Figma: a Design file, exported frames, or a Figma Make project) into an enterprise-grade React Native foundation, for Expo or bare CLI. Scripts and templates do the mechanical work, so the agent spends tokens only on analysis, the user decisions (Figma? runtime? Firebase?) and design-driven UI.

What a generated project contains:

- every BRD screen as a typed, router-agnostic component, wired into typed navigation (Expo Router or React Navigation): stacks, or the tabs / drawer / mixed layout the BRD or Figma shows, with a session-driven auth/app split
- `core/api`: axios client with interceptors (`ApiError`, timeout/cancel, bearer token, single-flight 401 refresh + one retry, sign-out only when the refresh is refused, never offline); TanStack Query client with a transient-only retry policy and mutation error toasts
- Zustand session store backed by secure storage (expo-secure-store / react-native-keychain)
- toast service, root error boundary, redacting logger, typed env config, light/dark theme following the OS (one constant pins a single palette), `hs/vs/ms` scaling, SVG-as-component imports (`react-native-svg` + Metro transformer, typed, Jest-mocked), one global font setup (`core/theme/fonts.ts` weight map, system font until files are added; expo-font loading gate / CLI `npm run fonts:link`)
- optional Firebase Crashlytics + Analytics (asked at setup) behind a never-throwing `core/monitoring` facade (no-op until the Firebase files are added); declined = the same facade as no-ops, switchable later with `"firebase": true` + `generate --refresh`
- Jest + RN Testing Library suites, ESLint layer boundaries, CI workflow, `ARCHITECTURE.md`, `README.md`, inventory/navigation/traceability docs

Package layout:

- `SKILL.md` - always loaded (~1.3k tokens). `references/` - loaded on demand.
- `scripts/scaffold.py` - `generate` (templates, screens, navigation, tests, docs; `--configure` wires a greenfield app; `--refresh` also prunes stale generated routes), `native` (React Native Firebase wiring), `mark` / `status` (resumable phases). `blueprint.py` (model + checks) and `navgen.py` (navigation generators) are its modules.
- `scripts/validate_project.py` - quiet structural check (routes vs blueprint, layer rules, raw HTTP only in core/api, placeholder screens, foundation present).
- `scripts/validate_skill.py` - package + token-budget check.
- `assets/templates/` - copied, never read by the agent. `examples/` - sample BRD, golden blueprint, test prompts with pass criteria.

Install: place the folder in your agent's skills directory (`~/.claude/skills/`, `.agents/skills/`, ...). Verify: `python3 scripts/validate_skill.py`.

Verified against Expo SDK 58 (React Native 0.88) and React Native 0.89 (CLI) with stack, tabs and drawer+tabs layouts (typecheck, lint, tests, production bundles, Expo prebuild, CLI iOS build). Versions are resolved by the package manager at generation time, never pinned in the skill.
