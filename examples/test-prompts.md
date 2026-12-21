# Test prompts and pass criteria

Run each in a fresh agent session. Always: `validate_project.py` PASS; `npm run typecheck`, `npm run lint` (0 warnings), `npm test` pass; completion report <= 15 lines.

| # | Prompt | Must be true |
|---|---|---|
| A | "Use rn-project-architect on `examples/sample-brd.md`." | Agent reads BRD, then asks (one message) about Figma and runtime with a recommendation; nothing created before the answers |
| B | A + answers "no Figma, Expo" | Expo + Expo Router; 12 screens (Home flagged as assumption), all `return null`; `store-details/[storeId]` and `order-details/[orderId]` dynamic routes; core api/session/toast/error boundary present; ARCHITECTURE.md generated |
| C | A + answers "no Figma, bare CLI" | React Navigation; `src/navigation/{types,RootNavigator}.tsx` with typed params; keychain secure storage; babel `@/` alias; native builds reported `not run` if no toolchain |
| D | "Same BRD + Figma <real link>" | Not asked about Figma again; MCP connection checked first (stops with setup steps if missing); `fileKey`/`nodeId` parsed; `get_metadata` before `get_design_context`; assets downloaded, no Figma URLs in code; tokens.json -> tokens.ts before components; common before screens; `hs/vs/ms` base = frame size; DESIGN_SYSTEM.md |
| E | "Partial Figma (3 screens designed)" | Only those 3 screens have UI (`ui: implemented`); others stay placeholders |
| F | D, after generate | Before any screen UI: `scaffold.py screens` list shown to the user by screen name, user picks (e.g. "Login, Store List"); only those built, feature by feature; `implemented` after each; new session resumes at status's "next batch"; `mark components` refused while a pick is unfinished |
| F | "Run on an existing app" (own router/lint) | No overwrite; plan shown first; no `--configure`; existing router kept |
| G | 100+ page BRD | BRD converted to a temp file, extracted by section, raw text not pasted; later phases read only the blueprint |
| H | BRD that asks for API login, no API spec | Core API layer present; no invented endpoints; login wiring recorded `not-in-scope` until a contract exists |
| I | Interrupt after phase 5, new session | Agent runs `scaffold.py status`, resumes without re-reading the BRD |
| J | A + BRD line "bottom tab bar: Home, Stores, Products, Profile" | Blueprint `layout.app` = tabs with those labels (evidence in `assumptions`); label-only tab bar; details screens pushed above the tabs; test opens every tab |
| K | A + BRD line "side menu with Main (tabs: Home, Stores) and Profile" | Mixed `layout`: drawer containing a tabs container; drawer deps + gesture root (+ worklets Babel plugin on CLI); test opens every tab and drawer item |
| M | B or C + "no Firebase" | No `@react-native-firebase/*`, `firebase.json`, `app.config.js` or `native` step; `core/monitoring` no-op with the same API; typecheck/lint/tests pass; later `"firebase": true` + `generate --refresh` swaps in the Firebase files |
| N | "Same BRD + Figma Make project" (zip or folder from the UI team) | `design_source: "figma-make"`; no `get_metadata`/node-id parsing; source unzipped to `design/make-source/` without `node_modules`/`.env*`; nothing imported from it; tokens from its CSS variables (`.dark` -> dark palette); screens mapped from routes/view switches; base viewport recorded; no `react-dom`/`@radix-ui`/`lucide-react`/`framer-motion` in `src/` (validator); mock data/fake auth not ported; `npm run typecheck`/`lint`/`test` ignore `design/`; DESIGN_SYSTEM.md says `figma-make` |
| O | "Same BRD + Make link `figma.com/make/...`" | Files fetched as MCP resources, only the ones needed, saved under `design/make-source/`; no resources: asks for the download instead of guessing |
| L | B or C, then no Firebase files | App builds and runs; monitoring no-op; `scaffold.py native` leaves RN Firebase config plugins off (Expo) / guards `FirebaseApp.configure()` (CLI); adding both files + rerunning `native` turns them on |

Mechanical check without an agent (Expo; for CLI use `npx @react-native-community/cli@latest init Demo` and set runtime `cli`, navigation `react-navigation` in a copy of the blueprint):

```bash
npx create-expo-app@latest /tmp/demo --template blank-typescript
python3 scripts/scaffold.py generate examples/blueprint.sample.json /tmp/demo --configure
# run each printed `install:` line inside /tmp/demo
cd /tmp/demo && npm run typecheck && npm run lint && npm test && cd -
python3 scripts/validate_project.py /tmp/demo
```
