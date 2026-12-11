# Figma -> Code (design-system first)

## Access and evidence

| Source | You can recover |
|---|---|
| Live file + Figma MCP | frames, components, variables/styles, constraints, assets, prototype links, Code Connect |
| Exported frames/SVG/PDF | layout and assets; no variants or prototype links |
| Screenshots | approximate visuals only |
| None | BRD-only mode |

A URL alone is not access; if the MCP fails, ask for exports only when UI is required. Never fabricate values; mark approximate ones. Navigation without prototype links is `inferred`.

Precedence: BRD wins for rules/roles/data; Figma wins for visuals and demonstrated transitions. Log conflicts in the blueprint `conflicts`.

## Figma MCP setup

Use Figma's official MCP server (tools `create_session`, `get_metadata`, `get_variable_defs`, `get_design_context`, `get_screenshot`, `get_code_connect_map`, `download_assets`). Either:

- Remote: `claude mcp add --transport http figma https://mcp.figma.com/mcp`, then `/mcp` to sign in (or the claude.ai Figma connector).
- Desktop: enable the Dev Mode MCP server in Figma preferences, then `claude mcp add --transport http figma-desktop http://127.0.0.1:3845/mcp`.

Check the tools are listed first; if not connected, give the user the steps above and stop the design phase. If the `figma-design-to-code` skill is available, load it before the first `get_design_context` call and pass its name in `skillNames`.

URL parsing: `figma.com/design/<fileKey>/<name>?node-id=12-345` -> `fileKey`, `nodeId` `12:345` (dash becomes colon). Branch URLs (`/design/<fileKey>/branch/<branchKey>/`) use `branchKey` as the file key. No `node-id`: start at the page level with `get_metadata`. Store `fileKey` and every frame's `nodeId` in `design/inventory.json`. Then call `create_session` once (file key + short task description) and pass its `sessionId` on every later file-tool call.

## Cheap extraction order

1. `get_metadata` on the page/node: frame tree only. Map frames to blueprint screens by name and content; flag orphan frames; ignore overlays/components as screens. Record frame `nodeId`, width x height.
2. `get_variable_defs` once (on a representative frame) -> `design/tokens.json`. No variables: derive from styles in design context, mark them `source: "styles"`.
3. `get_code_connect_map` once: mapped nodes reuse the mapped code component instead of rebuilding it.
4. `get_design_context` per in-scope frame, small parallel batches, with a screenshot in the same call (or `get_screenshot` if none returned) saved to `design/frames/<screenId>.png`. The screenshot is the visual target, never an asset in code.
5. Sparse/truncated response (large frame): do not build from it; request each visible section's child `nodeId` (from metadata) in one parallel `get_design_context` batch.
6. Cache everything in `design/`; never re-fetch. `design/inventory.json` = `{fileKey, screens: {<screenId>: {frame, nodeId, ...}}}`, per screen: frame name, `nodeId`, viewport, sections (child `nodeId`s), text styles, colours, assets, patterns, states (loading/empty/error/disabled/selected: frame `nodeId` or `missing`), prototype target.

## Translating MCP output to React Native

`get_design_context` returns React + Tailwind as a reference, not RN code. Translate, never paste:

- `div`/`span`/`img` -> `View`/`Text`/`Image` or SVG component; all text inside `Text` via the common text wrapper.
- Tailwind classes and hex/px literals -> theme tokens (`colors.*`, typography, spacing, radius) and `hs/vs/ms`; a value with no token is a token gap: add the token or log it, never inline it.
- Absolute positioning -> flexbox (auto layout maps to `flexDirection`, `gap`, `padding`, `alignItems`/`justifyContent`); keep absolute only for true overlays.
- Shadows -> iOS `shadow*` + Android `elevation` from the elevation tokens. Blur/backdrop effects: approximate and log in `DESIGN_SYSTEM.md`.
- Hover/web-only CSS: drop; pressed states use `Pressable`.
- Frame taller than viewport -> `ScrollView`/`FlashList`; header/footer fixed as shown.

## Assets

SVG-as-component support is generated in every mode (see ARCHITECTURE.md "Assets and SVG"); do not re-add it.

- Download assets at once (URLs are temporary) from `get_design_context`'s URLs, else `download_assets` (`svgAssets`, `rawImages`; extension from `format`). No Figma URL may remain in code.
- Folders: `src/assets/icons/`, `src/assets/illustrations/` (`.svg`), `src/assets/images/` (PNG/JPG, `@2x`/`@3x`). Kebab-case names from layers (`Icon / Cart` -> `cart.svg`).
- `import CartIcon from '@/assets/icons/cart.svg'`, sized with `ms()`; keep root width/height and viewBox. Never redraw, edit paths or swap an asset. Only edit: a monochrome icon's fill/stroke -> `currentColor` (themed via `color`), logged in `DESIGN_SYSTEM.md`.
- Data-driven imagery (avatars, product photos, API SVGs) stays a prop/remote URI (`Image`, `SvgUri`).

## Build order (do not skip)

1. **Tokens** -> `src/core/theme/tokens.ts`: semantic colour roles (text, surface, border, action, status), typography (family, size, weight, line height, letter spacing), spacing, radius, elevation. Prefer Figma variables; normalise near-duplicates only with a documented mapping. Keep brand colours exact. Light/dark from variable modes when present; otherwise one palette.
2. **Scaling**: set `BASE_WIDTH`/`BASE_HEIGHT` in `core/theme/scale.ts` to the Figma frame size; use `hs` (horizontal), `vs` (vertical), `ms` (moderate: fonts, icons, radii) instead of raw numbers.
3. **Fonts** (setup generated; ARCHITECTURE.md "Fonts"): one file per Figma weight in `src/assets/fonts/`, named by PostScript name; set `FONT_FAMILIES` in `core/theme/fonts.ts`, then Expo `fontAssets.ts` / CLI `npm run fonts:link`. Text uses `typography.weight.*`. Figma has no font files: ask the user, never substitute silently.
4. **Common components** (only patterns used across features; Figma components/instances are the evidence): text wrapper, button variants, input/field, screen container (safe area), header, card/divider/badge, dialog/toast host. Figma variants -> typed props.
5. **Feature components** inside the owning feature, built from shared primitives; shared primitives never import features.
6. **Screens**: compose only; replace the generated stub, keep the same file, export name and props type. Use `showToast`/`ErrorBoundary` from `core`, not new ones. Local interactions only when design/BRD supports them; data-dependent actions stay inert. Label any sample content as sample.

Partial Figma: undesigned screens (or screens missing a BRD-required state frame) keep their `return null` stubs unless the user authorises inferred UI.

## Visual validation

If the app can run: capture each implemented screen on a device whose logical width matches the frame, compare with `design/frames/<screenId>.png`: layout, type, colour, spacing, assets (position, proportion), scroll. Fix high-impact diffs, re-capture. List screens not compared. Never claim pixel-perfect without a real comparison.

`DESIGN_SYSTEM.md` (<= 40 lines): Figma file key, token source (variables/styles/screenshots), approximations, token gaps, component list with Code Connect status, evidence limits.
