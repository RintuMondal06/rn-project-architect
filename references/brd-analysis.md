# BRD Analysis -> blueprint.json

Sources: BRD defines behaviour, roles, rules; Figma defines visuals and demonstrated transitions. Record conflicts in the blueprint; never silently drop a requirement.

## Extraction procedure (token-safe, works for 200-page BRDs)

1. Convert once to a temp file outside the repo: `pandoc -t plain` (docx), `pdftotext -layout` (pdf), or read csv/xlsx with a script. Never paste it into the conversation.
2. Index it: `grep -nE` for headings, requirement IDs, "screen|page|role|journey". Note line ranges per section.
3. Extract section by section (parallel subagents when available; each returns only JSON fragments, not prose). Per section capture: roles and permissions, requirements (ID + one line), screens, transitions, business rules/validations, native capabilities/permissions, ambiguities.
4. Merge into `.rn-architect/blueprint.json`, dedupe, assign IDs, then stop reading the raw BRD. Later phases use the blueprint only.

## Blueprint fields (see `examples/blueprint.sample.json`)

`app{name}`, `runtime`, `navigation`, `mode`, `entry{public,app}` (screen IDs), `roles[]`, `features[{id,name}]`, `screens[]`, `requirements[{id,text,status}]`, `transitions[{from,to,evidence}]`, `assumptions[]`, `open_questions[]`, `conflicts[]`.

Screen: `id` (e.g. `AUTH-LOGIN`), `component` (`LoginScreen`), `feature`, `flow` (`public`|`app`), `roles[]`, `req[]`, `design` (`not-provided|figma-designed|partial|inferred`), optional `params` (`{"storeId":"string"}`; types `string|number|boolean`, `?` suffix = optional), `ui` (`placeholder|implemented`), `entry[]`, `exits[]`.

Rules:
- One feature per business capability, not per screen. Modals, sheets and states are not screens unless the BRD/design makes them destinations.
- Screen names: PascalCase + `Screen`, business wording from the BRD, feature-qualified (`OrderDetailsScreen`, not `DetailsScreen`). One shared screen per role set unless workflows truly differ.
- Transition `evidence`: `confirmed` (BRD text or Figma prototype link) or `inferred`. Never infer a prototype link from proximity.
- A screen mentioned without a requirement (e.g. "Home" in navigation notes) gets `req: []` plus an assumption.
- Unknowns go to `open_questions`; do not invent product decisions.
- Requirement `status`: `scaffolded` | `implemented-ui` | `not-in-scope` (always for backend work) | `blocked`.

## BRD-only placeholder rules

- File `features/<feature>/screens/<Component>.tsx` exports a typed component that returns `null` with `// TODO: Implement UI when an approved design is available.`
- No `View`, `Text`, styles, icons, images, or a screen that prints its own name. Names live in files and docs.
- Provisional tokens exist only as a compile-ready scaffold, labelled not-approved, and are not used by placeholder screens.
- The scaffold generates the stubs, navigation, route types and the four generated docs; do not hand-write them.
