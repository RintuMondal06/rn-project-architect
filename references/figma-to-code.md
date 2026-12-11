# Figma -> Code (design-system first)

## Access and evidence

| Source | You can recover |
|---|---|
| Live file + connector | frames, components, variables/styles, constraints, assets, prototype links |
| Exported frames/SVG/PDF | layout and assets; no variants or prototype links |
| Screenshots | approximate visuals only |
| None | BRD-only mode |

A URL alone is not access; if the connector fails, ask for exports only when UI is required. Never fabricate values; mark approximate ones. Navigation without prototype links is `inferred`.

Precedence: BRD wins for rules/roles/data; Figma wins for visuals and demonstrated transitions. Log conflicts in the blueprint `conflicts`.

## Cheap extraction order (live connector)

1. Page/frame tree only (metadata). Map frames to blueprint screens; flag orphan frames; ignore overlays as screens.
2. Variables/styles once -> `design/tokens.json`.
3. Per-frame design context in small batches, only for in-scope screens. No screenshots for every frame; use one per screen only when verifying visuals.
4. Cache everything in `design/` and do not re-fetch. Record per screen in `design/inventory.json`: frame name, viewport, sections, text styles, colours, assets, repeated patterns, states (loading/empty/error/disabled/selected), prototype target.

## Build order (do not skip)

1. **Tokens** -> `src/core/theme/tokens.ts`: semantic colour roles (text, surface, border, action, status), typography (family, size, weight, line height), spacing, radius, elevation. Prefer Figma variables; normalise near-duplicates only with a documented mapping. Keep brand colours exact. No multi-theme unless required.
2. **Scaling**: set `BASE_WIDTH`/`BASE_HEIGHT` in `core/theme/scale.ts` to the Figma frame size; use `hs` (horizontal), `vs` (vertical), `ms` (moderate: fonts, icons, radii) instead of raw numbers.
3. **Fonts and assets**: load fonts before first render (hold the splash screen until ready); icons/illustrations as SVG via `react-native-svg` (or PNG @1x/2x/3x), named from Figma layers.
4. **Common components** (only patterns used across features): text wrapper, button variants, input/field, screen container (safe area), header, card/divider/badge, dialog/toast host.
5. **Feature components** inside the owning feature, built from shared primitives; shared primitives never import features.
6. **Screens**: compose only; replace the generated stub, keep the same file, export name and props type. Use `showToast`/`ErrorBoundary` from `core`, not new ones. Local interactions only when design/BRD supports them; data-dependent actions stay inert. Label any sample content as sample.

Partial Figma: undesigned screens keep their `return null` stubs unless the user authorises inferred UI.

## Visual validation

If the app can run: capture each implemented screen at the frame's viewport, compare layout, type, colour, spacing, assets, scroll; fix high-impact diffs; list screens not compared. Code review is not visual comparison. Never claim pixel-perfect without a real comparison.

`DESIGN_SYSTEM.md` (<= 40 lines): token source (variables/styles/screenshots), approximations, component list, evidence limits.
