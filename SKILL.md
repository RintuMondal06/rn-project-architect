---
name: rn-project-architect
description: Scaffold a React Native (Expo or CLI) foundation from a BRD and optional Figma design - feature-first structure, typed navigation, named screens, design tokens, validation. Use when starting a new RN app or establishing its foundation from requirements or Figma. Not for backend/API integration; BRD-only mode never designs UI.
compatibility: Needs repo file access, a terminal and python3. Figma connector optional (exported frames also work).
metadata:
  author: Abhijit
  version: "2.0.0"
---

# RN Project Architect

Scaffold a production-minded RN foundation from a BRD (+ optional Figma). Scripts and templates do the mechanical work; you do the analysis and the design-driven UI.

## Hard rules

1. **BRD-only = no UI.** Screens are named placeholders (`return null` + TODO). No invented layout, copy, colours, headers, tabs or icons. Navigation is a native stack with `headerShown: false`; tabs/drawer only if the BRD specifies them.
2. **Figma mode order: tokens -> common components -> feature components -> screens.** Never build screen by screen. Partial Figma: build only screens with design evidence (frame covers every BRD-required state); the rest stay placeholders.
3. **No backend.** No endpoints, API services/hooks, models or auth calls. Unconnected transport boundary only if asked.
4. Feature-first modular monolith, no extra layers or packages (`references/architecture.md`).
5. TypeScript strict, typed routes, secure defaults. Existing project: keep its conventions; never overwrite or delete without approval.
6. Report each check as passed / failed / not run / blocked. Never claim an unrun check passed.

## Modes (pick automatically, do not ask)

BRD-only (no design source) | Figma (every in-scope screen designed) | Partial Figma.

## Phases

Resume: if `.rn-architect/state.json` exists, run `python3 scripts/scaffold.py mark <proj> inspect` to see the next phase and continue there. After each phase run `scaffold.py mark <proj> <phase>`.

1. **inspect** - greenfield or existing? package manager, runtime, navigation, lint/test. Ask only if a missing choice blocks work.
2. **blueprint** - extract the BRD into `.rn-architect/blueprint.json` (`references/brd-analysis.md`, schema in `examples/blueprint.sample.json`). Afterwards do not re-read the raw BRD.
3. **design** (Figma only) - `references/figma-to-code.md`; outputs `design/tokens.json` and `design/inventory.json`.
4. **project** - pick runtime + navigation (`references/architecture.md`); create the app (`npx create-expo-app@latest` or the RN CLI template). For Expo Router remove template example routes first.
5. **generate** - `python3 scripts/scaffold.py generate <blueprint> <proj> [--configure]` (`--configure` for greenfield only). Install the packages it prints (`npx expo install ...`, never hand-pinned versions). Wire the app entry to `src/app/App.tsx` (React Navigation) or `expo-router/entry`.
6. **components** (Figma only) - tokens -> common -> feature -> screens, filling the generated stubs. Set `ui: "implemented"` in the blueprint per finished screen.
7. **docs** - write `README.md` and `ARCHITECTURE.md` (<= 40 lines each; include dependency reasons and token status). Add `DESIGN_SYSTEM.md` in Figma modes. Inventory, navigation map, traceability and assumptions are generated: `scaffold.py generate --refresh`.
8. **validate** - `references/quality.md`. Final report <= 15 lines.

## Load on demand

| Need | File |
|---|---|
| Runtime/navigation choice, structure, dependency rules | `references/architecture.md` |
| Reading the BRD, blueprint fields, placeholder rules | `references/brd-analysis.md` |
| Any Figma input | `references/figma-to-code.md` |
| Security, validation ladder, report | `references/quality.md` |

## Token rules

- Never paste the BRD or generated files into the conversation; convert the BRD to a temp text file and grep or read it in sections.
- Templates in `assets/templates/` are copied by the script, not read.
- Do not ask about things the BRD or repo already answers; record low-risk assumptions in the blueprint (`assumptions`).
- Do not add dependencies, folders or abstractions without a current need.
