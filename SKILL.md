---
name: rn-project-architect
description: Create an enterprise-grade React Native (Expo or CLI) project foundation from a BRD and optional Figma - every BRD screen with typed stack/tab/drawer navigation, axios API layer with token refresh, state management (TanStack Query + Zustand), secure session, light/dark theme, optional Firebase Crashlytics + Analytics, toast, error boundary, tests, CI, ARCHITECTURE.md; UI built from Figma when provided. Use when starting a new RN app from requirements or design. Asks first: Figma?, runtime (with a recommendation), Firebase?
compatibility: Needs repo file access, a terminal, node and python3. Figma MCP server optional (official Figma MCP, remote or desktop; exported frames also work).
metadata:
  author: Abhijit
  version: "3.1.0"
---

# RN Project Architect

Build a scalable, maintainable RN foundation from a BRD (+ optional Figma). Scripts and templates do the mechanical work; you do the analysis, the user's decisions and design-driven UI.

## Hard rules

1. **Ask, then build.** After reading the BRD, ask in one message (skip what the user already said): (a) Figma design (link or exports)? (b) runtime: your recommendation with a one-line BRD-based reason; user chooses Expo or bare CLI; (c) Firebase Crashlytics + Analytics: yes/no (no = no-op monitoring, addable later)? Build nothing before all are answered.
2. **BRD-only = no invented UI.** Screens are typed placeholders (`return null` + TODO). No invented layout, copy, colours, headers or icons. Tabs/drawer only when the BRD or Figma shows them (`layout`, `references/brd-analysis.md`): labels only, no icons (exception: the drawer keeps its default header with the menu button, so it stays reachable); otherwise native stacks.
3. **Figma order: tokens -> common components -> feature components -> screens.** Partial Figma: only screens whose frame covers every BRD-required state get UI. No screen UI before the user picks screens (phase 7).
4. **API: infrastructure yes, endpoints only from a contract.** The core API layer, query client and session are generated. Feature endpoints only from a provided API spec; never invent URLs, payloads or auth calls.
5. **No over-engineering.** Feature-first modular monolith; no DI, repositories, use-case layers or empty folders (`references/architecture.md`). Add a dependency only for a current need.
6. TypeScript strict, typed routes, secure defaults. Existing project: keep its conventions; never overwrite or delete without approval.
7. Report each check as passed / failed / not run / blocked. Never claim an unrun check passed.

## Phases

Resume: if `.rn-architect/state.json` exists, run `python3 scripts/scaffold.py status <proj>` and continue at the next phase (components: its "next batch"). After each phase run `scaffold.py mark <proj> <phase>`.

1. **inspect** - greenfield or existing? package manager, runtime, navigation, lint/test.
2. **blueprint** - BRD -> `.rn-architect/blueprint.json` (`references/brd-analysis.md`, schema `examples/blueprint.sample.json`), including the tab/drawer/mixed `layout` when the BRD names one. Afterwards do not re-read the raw BRD.
3. **decide** - ask rule 1's questions (`references/architecture.md` has the recommendation rules). Record runtime, navigation, mode (`brd-only` | `figma` | `partial-figma`) and `firebase` (true|false) in the blueprint.
4. **design** (Figma only) - `references/figma-to-code.md`: confirm the Figma MCP is connected, parse `fileKey`/`node-id` from the URL, then metadata -> variables -> design context + screenshot per frame -> `design/tokens.json`, `design/inventory.json`, `design/frames/`.
5. **project** - greenfield: `npx create-expo-app@latest <name> --template blank-typescript` or `npx @react-native-community/cli@latest init <Name>`.
6. **generate** - `python3 scripts/scaffold.py generate <blueprint> <proj> --configure` (`--configure` greenfield only: wires entry, tsconfig, babel/jest/eslint). Run every `install:` line it prints, in order (the last ones run `scaffold.py native`: Firebase native wiring, guarded so the app runs before the Firebase files exist; adding the files later needs only a rebuild). On ERESOLVE, pin the conflicting peer to the project's React version; never `--force`/`--legacy-peer-deps`.
7. **components** (Figma only) - show the user `scaffold.py screens <proj>` (by screen name); ask which to build. Record: `select <proj> <names...>` or `--all` (incomplete frames only with their OK: `--authorise-inferred`). Build those in rule 3 order, one feature batch at a time; after each screen `implemented <proj> <name>`.
8. **docs** - `ARCHITECTURE.md`, `README.md` and `docs/` are generated; review them, add decisions specific to this app. Figma modes: add `DESIGN_SYSTEM.md`. After blueprint edits: `scaffold.py generate --refresh`.
9. **validate** - `references/quality.md` ladder. Final report <= 15 lines.

## Load on demand

| Need | File |
|---|---|
| Runtime recommendation, structure, state, dependency rules | `references/architecture.md` |
| Reading the BRD, blueprint fields, placeholder rules | `references/brd-analysis.md` |
| Any Figma input | `references/figma-to-code.md` |
| Security, API scope, validation ladder, report | `references/quality.md` |

## Token rules

- Never paste the BRD or generated files into the conversation; convert the BRD to a temp text file and grep or read it in sections.
- Templates in `assets/templates/` are copied by the script, not read.
- Do not ask about anything the BRD or repo already answers; record low-risk assumptions in the blueprint (`assumptions`).
