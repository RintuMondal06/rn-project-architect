# RN Project Architect

A portable Agent Skill that turns a Business Requirements Document (BRD), with optional Figma evidence, into a maintainable React Native project foundation. It supports Expo and React Native CLI and keeps backend/API integration out of scope.

## What it does

- Analyses the BRD into a structured `.rn-architect/blueprint.json`.
- Scaffolds feature-first folders, named screen files, typed navigation and traceability documents.
- Supports BRD-only mode (blank screen placeholders, no invented UI), Figma mode and partial-Figma mode.
- Copies shared infrastructure templates for configuration, theme tokens, logging, session shell and storage boundaries.
- Preserves existing files by default; `--refresh` only updates files marked as generated.
- Includes structural validators for the skill package and generated projects.

## Package layout

- `SKILL.md` — agent instructions and workflow.
- `references/` — BRD extraction, architecture, Figma-to-code and quality guidance.
- `scripts/scaffold.py` — scaffold generation and resumable phase markers.
- `scripts/validate_skill.py` — package structure and instruction-budget checks.
- `scripts/validate_project.py` — generated-project structural checks.
- `assets/templates/` — shared, Expo, CLI and React Navigation templates.
- `examples/` — sample BRD, sample blueprint and behavioural test prompts.

## Install

Copy the `rn-project-architect/` directory into the skills directory supported by your coding agent. Examples include `~/.claude/skills/` and `.agents/skills/`. Agent discovery and installation conventions vary; the portable `SKILL.md` is the source of truth.

## Validate the package

From this directory:

```bash
python3 scripts/validate_skill.py
python3 -m py_compile scripts/*.py
```

## Generate a foundation

1. Ask your agent to use this skill with the BRD and specify Expo or React Native CLI only when a preference is needed.
2. Let the agent inspect the project and derive `.rn-architect/blueprint.json` from the BRD. Figma is optional.
3. Create the native project using the selected runtime and router.
4. Run the scaffold:

```bash
python3 scripts/scaffold.py generate .rn-architect/blueprint.json . --configure
```

Use `--configure` only for a new greenfield app. Existing projects should be inspected first and normally scaffolded without it.

5. Install the printed dependencies using the runtime's recommended package manager (`npx expo install` for Expo). Complete the entry-point wiring described by the script.
6. In Figma mode, implement in this order: semantic tokens, genuinely reusable shared components, feature components, then screens. In BRD-only mode, keep the screens as `return null` placeholders.
7. Author the project-level `README.md` and `ARCHITECTURE.md`, then validate:

```bash
python3 scripts/validate_project.py . --mode brd-only
```

Use `figma` or `partial-figma` as appropriate. The validator is structural; run TypeScript, lint, tests, platform builds and visual comparisons separately when the toolchain is available.

## Safety and scope

No backend endpoints, API services, authentication requests or server-state integration are generated. Client-side route guards are UX only, not authorization. Never put secrets in app-bundled environment variables or plain storage. The generated output is a foundation, not a claim of production readiness.

## Known limitations

- The scripts perform structural generation and checks, not a React Native compile or device build.
- Package versions must be resolved against the app's installed runtime and current Expo/React Native compatibility.
- Figma URLs alone do not grant design access; use an available connector or exported frames/assets.
- Generated docs include the inventory, navigation, traceability and assumptions. Project-level README and architecture documentation are authored by the agent during the docs phase.
