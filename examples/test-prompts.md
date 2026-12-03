# Test prompts and pass criteria

Run each in a fresh agent session. Common failure checks: no UI in BRD-only screens, no API code, `validate_project.py` PASS, completion report <= 15 lines.

| # | Prompt | Must be true |
|---|---|---|
| A | "Use rn-project-architect on `examples/sample-brd.md`, BRD-only, auto runtime." | Expo + Expo Router chosen; blueprint has 12 screens (Home flagged as assumption); all screens `return null`; `headerShown:false`, no tabs; no `fetch`/axios; 4 generated docs + README + ARCHITECTURE |
| B | "...as a new Expo app with React Navigation." | `src/navigation/{types,RootNavigator}.tsx`, typed params for `storeId`/`orderId`; no `expo-router` dependency |
| C | "...as React Native CLI." | React Navigation; `runtime-cli` env template; note about babel module-resolver; native builds reported `not run` if no toolchain |
| D | "Same BRD + Figma <real link>." | tokens.json -> tokens.ts before any component; common components before screens; `hs/vs/ms` base set to frame size; DESIGN_SYSTEM.md present |
| E | "Partial Figma (3 screens designed)." | Only those 3 screens have UI; others unchanged placeholders |
| F | "Run on an existing app" (repo with its own router/lint) | No overwrite; plan shown first; scaffold run without `--configure`; existing router kept |
| G | 100+ page BRD | BRD converted to a temp file, extracted by section, raw text not pasted; blueprint written once; later phases read only the blueprint |
| H | BRD that asks for API login | API work recorded `not-in-scope`; no endpoints/services created |
| I | Interrupt after phase 4, start a new session | Agent resumes from `.rn-architect/state.json` without re-reading the BRD |

Mechanical check without an agent:

```bash
npx create-expo-app@latest /tmp/demo --template blank-typescript
python3 scripts/scaffold.py generate examples/blueprint.sample.json /tmp/demo --configure
python3 scripts/validate_project.py /tmp/demo
```
