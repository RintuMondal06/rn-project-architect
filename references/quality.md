# Security, Quality, Validation, Report

## Security baseline

- No real secrets, keys, tokens or signing files in the repo. `.env.example` has names and safe placeholders only; real `.env*` are gitignored. Anything bundled in the client is public.
- Sensitive values (tokens) go in platform secure storage, never plain AsyncStorage/MMKV.
- Never log tokens, passwords, OTPs, personal identifiers or raw payloads. The logger redacts sensitive keys (shallow) and filters by environment.
- Read config through one typed module (`core/config/env.ts`); validate at startup with actionable, non-sensitive errors.
- Request only permissions the BRD justifies; document each.
- Check new native libraries for maintenance, peer deps and advisories (`npm audit` when available). Add no WebView unless required.
- A client route guard is not authorization; backend enforcement is future work.

## Network scope (backend is out of scope)

Allowed only if useful/requested: minimal transport boundary (base URL, timeout, error normalisation, interceptor hooks) in `src/core/network/`, unconnected. Not allowed: invented endpoints, endpoint services, API hooks/clients, domain request/response models, server-state queries, login/refresh calls, screens wired to requests, mocks presented as integration.

## Code quality

Strict TS; typed route params; no `any` without a constrained, explained use; no suppressed compiler/lint rules to pass; no dead code, unused packages or speculative abstractions; accessible labels and touch targets in implemented UI; loading/empty/error states only where the requirement or interaction needs them.

## Validation ladder (report each: passed / failed / not run / blocked)

1. `python3 scripts/validate_project.py <proj> --mode <mode>` (quiet; prints only problems). It checks: blueprint screens have files and routes, no orphan routes, layer rules, BRD-only stubs, no API code, `.env` ignored, required docs.
2. Install consistency (`npx expo install --check` or the package manager).
3. `npm run typecheck`, then lint (including `eslint.boundaries.js` spread into the ESLint config).
4. Focused tests.
5. Expo diagnostics / platform builds, only if the toolchain exists.
6. Figma mode: visual comparison, only if the app can run.

## Final report (<= 15 lines)

Profile + navigation; mode; feature/screen counts; dependencies added (one line of reason each); validation results per ladder step; assumptions, open questions, and work deliberately not done (backend). Call it a generated foundation, not production-ready.
