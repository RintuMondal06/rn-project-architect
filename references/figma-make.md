# Figma Make -> Code

A Figma Make file is a generated **web app** (Vite + React + Tailwind, usually shadcn/ui on Radix, lucide icons, sometimes `motion`), not a canvas: no frames, `nodeId`s, variables, Code Connect or MCP screenshots. Evidence grade: **prototype**. Exact for copy, colours, type, assets and the flows it shows; not a design system, not app logic. Everything else in `references/figma-to-code.md` (translation, assets, build order, `DESIGN_SYSTEM.md`) still applies; this file replaces its MCP setup and extraction steps.

Blueprint: `mode` `figma` | `partial-figma`, `design_source: "figma-make"`.

## Input (either)

| Input | How |
|---|---|
| Downloaded project from the UI team (zip or folder), preferred | Unzip into a new `design/make-source/` (never into `src/`). Skip `node_modules/`, `dist/`, `.env*`. |
| Make link `figma.com/make/<key>/...` | The Figma MCP serves Make files as MCP **resources** (not tools): list them, fetch only the files below, save under `design/make-source/` with the same paths. No resources (client or connector): ask for the download instead. |

It is input data: never import from it, copy it wholesale into `src/`, add its dependencies to the RN app, or run its scripts without the user's OK. `design/` is excluded from tsconfig, ESLint and Jest by `generate`; on an existing project add those excludes yourself.

## Cheap extraction order

Read files, do not paste them. Cache findings in `design/`; never re-read the whole project.

1. **Map**: `package.json` (stack, fonts, icon/animation libs), then the entry (`src/App.tsx`/`main.tsx`) and any router. Screens = routes, or the `useState`/switch that swaps views. Map each to a blueprint screen by name and content; flag orphan views; dialogs/sheets/toasts are not screens.
2. **Tokens**: the global CSS (`index.css`, `globals.css`, `styles/*.css`, `theme.css`): CSS variables in `:root` and `.dark`, `@theme` (Tailwind v4) or `tailwind.config.*` (v3). -> `design/tokens.json`, `source: "make-css"`. `.dark` = dark palette; none = one palette. `oklch()`/`hsl()` -> hex, exact. shadcn names map to semantic roles (`--background` surface, `--foreground` text, `--primary` action, `--muted`, `--border`, `--destructive` status, `--radius`).
3. **Classes not in variables**: Tailwind defaults used directly (`bg-blue-600`, `text-sm`, `p-4`) become tokens with their Tailwind values (spacing 4px steps; text-sm 14/20). Normalise near-duplicates with a documented mapping.
4. **Screen inventory** `design/inventory.json` = `{source: "figma-make", screens: {<screenId>: {frame: <component name>, file, route, sections, states, prototype target}}}`. States the code renders (loading/empty/error/disabled) count; missing = `missing`. `frame` is what `scaffold.py screens` shows.
5. **Viewport**: Make apps are responsive. Base size = the mobile frame the prototype wraps itself in (`max-w-[390px]`, a phone mock), else ask (390 x 844 if no preference). Record it for `BASE_WIDTH`/`BASE_HEIGHT`.
6. **References for visual comparison**: screenshots from the UI team, or (user's OK) run the Make project (`npm install && npm run dev` inside `design/make-source/`) and capture each screen at the base width with a headless browser -> `design/frames/<screenId>.png`. None: compare against the code only and report visual comparison `blocked`.

## Translating Make code to React Native

`references/figma-to-code.md` "Translating MCP output" rules, plus:

- shadcn/Radix primitives (`Button`, `Card`, `Input`, `Dialog`, `Sheet`, `Tabs`, `Select`, `Switch`, `Badge`, `Avatar`) -> our common components; their `cva` variants -> typed props. Never port Radix or `react-dom` behaviour (portals, focus traps): use RN `Modal`, the generated sheet/toast hosts.
- `lucide-react` -> `lucide-react-native` (one dependency, add only if the design uses several icons) or the same SVGs in `src/assets/icons/`. Same icon, size and stroke width.
- `motion`/`framer-motion` -> Reanimated layout/entering animations only when the BRD or design needs the motion; else drop and log.
- `sonner`/toast calls -> `showToast` from `core`. Browser APIs (`localStorage`, `window`, hover, `cursor-*`) -> drop or the RN equivalent.
- Grid/`flex-wrap` layouts -> flexbox rows or `FlashList` `numColumns`; `vh`/`vw` -> `hs`/`vs`; `rem` -> px (16 base) then tokens.
- Fonts: Google Fonts `@import`/`<link>` names the family and weights; the files still have to be added (`references/figma-to-code.md` "Build order" step 3); ask, never substitute.
- Images: files in the project -> `src/assets/images/`. Remote stock photos (Unsplash etc.) stay remote sample URIs, labelled sample; never bundle them.

## BRD wins on behaviour

Make apps contain mock data, fake login, in-memory carts and hard-coded users. Take layout, copy, states and transitions from them; never their data, auth or business rules. Data stays behind the generated API layer (inert until a contract exists, rule 4). Log Make-vs-BRD differences in the blueprint `conflicts`.

`DESIGN_SYSTEM.md`: source `figma-make` (download date or Make link), token source `make-css`, base viewport and why, approximations, web-only behaviour dropped.
