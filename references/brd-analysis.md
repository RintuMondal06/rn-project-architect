# BRD Analysis -> blueprint.json

Sources: BRD defines behaviour, roles, rules; Figma defines visuals and demonstrated transitions. Record conflicts in the blueprint; never silently drop a requirement.

## Extraction procedure (token-safe, works for 200-page BRDs)

1. Convert once to a temp file outside the repo: `pandoc -t plain` (docx), `pdftotext -layout` (pdf), or read csv/xlsx with a script. Never paste it into the conversation.
2. Index it: `grep -nE` for headings, requirement IDs, "screen|page|role|journey". Note line ranges per section.
3. Extract section by section (parallel subagents when available; each returns only JSON fragments, not prose). Per section capture: roles and permissions, requirements (ID + one line), screens, transitions, business rules/validations, native capabilities/permissions, ambiguities.
4. Merge into `.rn-architect/blueprint.json`, dedupe, assign IDs, then stop reading the raw BRD. Later phases use the blueprint only.

## Blueprint fields (see `examples/blueprint.sample.json`)

`app{name,slug}`, `runtime`, `navigation`, `mode`, `design_source` (Figma modes: `figma-design|figma-make|exports`) (set in the decide phase), `entry{public,app}` (screen IDs), optional `layout{public?,app?}`, `roles[]`, `features[{id,name}]`, `screens[]`, `requirements[{id,text,status}]`, `transitions[{from,to,evidence}]`, `assumptions[]`, `open_questions[]`, `conflicts[]`.

Screen: `id` (e.g. `AUTH-LOGIN`), `component` (`LoginScreen`), `feature`, `flow` (`public`|`app`), `roles[]`, `req[]`, `design` (`not-provided|figma-designed|partial|inferred`), optional `params` (`{"storeId":"string"}`; types `string|number|boolean`, `?` suffix = optional; entry screens take no required params), `ui` (`placeholder|implemented`), `entry[]`, `exits[]`.

Rules:
- One feature per business capability, not per screen. Modals, sheets and states are not screens unless the BRD/design makes them destinations.
- Screen names: PascalCase + `Screen`, business wording from the BRD, feature-qualified (`OrderDetailsScreen`, not `DetailsScreen`). One shared screen per role set unless workflows truly differ.
- Transition `evidence`: `confirmed` (BRD text or Figma prototype link) or `inferred`. Never infer a prototype link from proximity.
- A screen mentioned without a requirement (e.g. "Home" in navigation notes) gets `req: []` plus an assumption.
- Unknowns go to `open_questions`; do not invent product decisions.
- Requirement `status`: `scaffolded` | `implemented-ui` | `not-in-scope` (server-side work, or endpoints without an API contract) | `blocked`.

## Navigation layout (tabs / drawer / mixed)

Detect, never guess. Evidence: BRD wording ("bottom navigation", "tab bar", "tabs: A, B, C", "side menu", "hamburger", "navigation drawer") or Figma (a tab bar or drawer frame repeated across screens). No evidence: omit `layout` (native stacks only) and add an `open_questions` entry. Quote the evidence in `evidence` (required; the scaffold rejects a layout without it) and drop any "no tabs/drawer" assumption.

```json
"layout": { "app": { "type": "drawer", "evidence": "BRD 4.2: 'side menu with Main (tabs: Home, Stores) and Profile'", "items": [
  { "id": "main", "label": "Main", "type": "tabs", "items": [
    { "id": "home", "label": "Home", "screens": ["HOME"] },
    { "id": "stores", "label": "Stores", "screens": ["STORE-LIST", "STORE-DETAILS"] } ] },
  { "id": "profile", "label": "Profile", "screens": ["PROFILE", "SETTINGS"] } ] } }
```

- `type`: `tabs` | `drawer`; one nested container at most, of the other type (tabs inside a drawer = mixed).
- Item: `id` (kebab, unique), `label` (the BRD's wording; shown as the tab/drawer title, no icons), `screens` (first = the item's start screen, no required params; the rest form its stack).
- Screens of the flow not placed in `layout` are pushed above the tabs/drawer (details, checkout, wizards). `entry` must be the first layout screen.
- The scaffold validates all of this; fix the blueprint, never the generated navigation.

## BRD-only placeholder rules

- File `features/<feature>/screens/<Component>.tsx` exports a typed component (props = route params) that returns `null` with `// TODO: Implement UI when an approved design is available.`
- No `View`, `Text`, styles, icons, images, or a screen that prints its own name. Names live in files and docs.
- Provisional tokens exist only as a compile-ready scaffold, labelled not-approved, and are not used by placeholder screens.
- The scaffold generates stubs, navigation, route types, tests, `ARCHITECTURE.md`, `README.md` and `docs/`; do not hand-write them.
