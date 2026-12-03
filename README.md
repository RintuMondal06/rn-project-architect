# RN Project Architect (v2)

Agent skill that scaffolds a React Native foundation from a BRD and optional Figma. Scripts and templates do the mechanical work, so the agent spends tokens only on analysis and design-driven UI.

- `SKILL.md` - always loaded (~1k tokens). `references/` - loaded on demand.
- `scripts/scaffold.py` - `generate` (templates, screen stubs, navigation, generated docs from `.rn-architect/blueprint.json`) and `mark` (phase checkpoints for resuming).
- `scripts/validate_project.py` - quiet structural check (routes vs blueprint, layer rules, BRD-only stubs, no API code).
- `scripts/validate_skill.py` - package + token-budget check.
- `assets/templates/` - copied, never read by the agent. `examples/` - sample BRD, golden blueprint, test prompts with pass criteria.

Install: place the folder in your agent's skills directory (`~/.claude/skills/`, `.agents/skills/`, ...). Verify: `python3 scripts/validate_skill.py`.

Known limits: Expo Router output is generated but not compile-tested here; version compatibility is resolved by `npx expo install` at generation time.
