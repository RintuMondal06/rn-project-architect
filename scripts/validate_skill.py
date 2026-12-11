#!/usr/bin/env python3
"""Validate skill package structure and token budget (stdlib only).

  validate_skill.py [SKILL_DIR] [--max-skill-tokens 1400] [--max-ref-tokens 1800]
Token estimate = characters / 4. Prints a compact budget table; exit 1 on any failure.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def tokens(path: Path) -> int:
    return len(path.read_text(encoding="utf-8")) // 4


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--max-skill-tokens", type=int, default=1400)
    ap.add_argument("--max-ref-tokens", type=int, default=1800)
    args = ap.parse_args()
    root = args.root.resolve()
    fails: list[str] = []

    skill = root / "SKILL.md"
    if not skill.is_file():
        print(f"FAIL: SKILL.md not found in {root}")
        return 1
    content = skill.read_text(encoding="utf-8")
    parts = content.split("\n---", 2)
    if not content.startswith("---\n") or len(parts) < 2:
        print("FAIL: SKILL.md needs YAML frontmatter")
        return 1
    front = parts[0]
    name = re.search(r"^name:\s*([a-z0-9-]+)\s*$", front, re.MULTILINE)
    desc = re.search(r"^description:\s*(.+?)\s*$", front, re.MULTILINE)
    if not name or len(name.group(1)) > 64 or name.group(1) != root.name:
        fails.append("frontmatter name must be lowercase kebab-case and match the directory name")
    if not desc or len(desc.group(1)) > 1024:
        fails.append("description missing or over 1024 characters")

    refs = sorted((root / "references").glob("*.md"))
    required = ["scripts/scaffold.py", "scripts/validate_project.py", "examples/blueprint.sample.json",
                "assets/templates/common", "assets/templates/runtime-expo", "assets/templates/runtime-cli"]
    fails += [f"missing: {r}" for r in required if not (root / r).exists()]
    fails += [f"SKILL.md does not reference references/{r.name}" for r in refs if f"references/{r.name}" not in content]
    for md in [skill, *refs]:
        for target in re.findall(r"`((?:references|scripts|examples|assets)/[^`\s]+)`", md.read_text(encoding="utf-8")):
            clean = re.sub(r"[<>*{}].*$", "", target).rstrip("/")
            if clean and not (root / clean).exists() and not clean.endswith(("/", ".")):
                fails.append(f"{md.relative_to(root)} mentions missing path: {target}")

    skill_tokens = tokens(skill)
    ref_tokens = {r.name: tokens(r) for r in refs}
    if skill_tokens > args.max_skill_tokens:
        fails.append(f"SKILL.md ~{skill_tokens} tokens exceeds {args.max_skill_tokens}")
    fails += [f"{n} ~{t} tokens exceeds {args.max_ref_tokens}" for n, t in ref_tokens.items() if t > args.max_ref_tokens]

    print(f"SKILL.md (always loaded): ~{skill_tokens} tok")
    for n, t in ref_tokens.items():
        print(f"  references/{n} (on demand): ~{t} tok")
    worst = skill_tokens + max(ref_tokens.values(), default=0) * 2
    print(f"typical run loads SKILL.md + 2-3 refs: ~{skill_tokens + sum(sorted(ref_tokens.values())[:3])}..{worst + max(ref_tokens.values(), default=0)} tok")
    for f in fails:
        print(f"FAIL: {f}")
    print("FAIL" if fails else "PASS", f"({len(fails)} issue(s))")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
