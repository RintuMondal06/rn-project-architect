#!/usr/bin/env python3
"""Quiet structural validator for projects built with rn-project-architect (stdlib only).

Prints only problems plus one summary line. Exit 1 on any FAIL.
Not a compiler, security audit or visual test: still run typecheck, lint, tests and builds.

  validate_project.py PROJECT [--mode brd-only|figma|partial-figma] [--json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

STATE_DIR = ".rn-architect"
IMPORT_RE = re.compile(r"""(?:from|import)\s+['"]([^'"]+)['"]""")
API_RE = re.compile(r"\bfetch\s*\(|\baxios\b|XMLHttpRequest|react-query|@tanstack/")
API_DEPS = ("axios", "@tanstack/react-query", "react-query", "swr", "@apollo/client", "urql")


def kebab(name: str) -> str:
    name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1-\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", name).lower()


def strip_jsonc(raw: str) -> str:
    raw = re.sub(r'("(?:\\.|[^"\\])*")|/\*[\s\S]*?\*/|//[^\n]*', lambda m: m.group(1) or "", raw)
    return re.sub(r",(\s*[}\]])", r"\1", raw)


def classify(rel: Path) -> tuple[str, str | None]:
    """(layer, feature) for a path relative to src/."""
    parts = rel.parts
    if not parts:
        return ("root", None)
    if parts[0] == "features" and len(parts) > 1:
        return ("features", parts[1])
    return (parts[0], None)


def resolve_import(spec: str, file: Path, src: Path) -> Path | None:
    if spec.startswith("@/"):
        return Path(spec[2:])
    if spec.startswith("."):
        try:
            return (file.parent / spec).resolve().relative_to(src.resolve())
        except ValueError:
            return None
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", type=Path)
    ap.add_argument("--mode", choices=["brd-only", "figma", "partial-figma"], default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    root = args.project.expanduser().resolve()

    fails: list[str] = []
    warns: list[str] = []
    checks = 0

    def check(ok: bool, message: str) -> bool:
        nonlocal checks
        checks += 1
        if not ok:
            fails.append(message)
        return ok

    if not check(root.is_dir(), f"project directory missing: {root}"):
        print("FAIL: " + fails[0])
        return 1

    pkg: dict = {}
    pkg_path = root / "package.json"
    if check(pkg_path.is_file(), "package.json missing"):
        try:
            pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            check(False, "package.json is not valid JSON")
    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}

    ts_path = root / "tsconfig.json"
    if check(ts_path.is_file(), "tsconfig.json missing"):
        try:
            ts = json.loads(strip_jsonc(ts_path.read_text(encoding="utf-8")))
            if ts.get("compilerOptions", {}).get("strict") is True:
                checks += 1
            elif ts.get("extends"):
                warns.append("tsconfig strict not set locally (extends a base): confirm strict is enabled")
            else:
                check(False, "TypeScript strict mode is not enabled")
        except json.JSONDecodeError:
            warns.append("tsconfig.json could not be parsed; confirm strict manually")

    gi = root / ".gitignore"
    check(gi.is_file() and any(l.strip() in (".env", ".env*", ".env.*") for l in gi.read_text(encoding="utf-8").splitlines()),
          ".gitignore must ignore .env files")

    src = root / "src"
    check(src.is_dir(), "src/ missing")

    for dep in API_DEPS:
        check(dep not in deps, f"backend/server-state dependency present (out of scope): {dep}")

    bp_path = root / STATE_DIR / "blueprint.json"
    bp: dict = {}
    if bp_path.is_file():
        try:
            bp = json.loads(bp_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            check(False, "blueprint.json is not valid JSON")
    else:
        warns.append("no .rn-architect/blueprint.json: blueprint/route checks skipped")

    mode = args.mode or bp.get("mode", "brd-only")
    navigation = bp.get("navigation")

    docs = ["README.md", "ARCHITECTURE.md", "docs/SCREEN_INVENTORY.md", "docs/NAVIGATION_MAP.md",
            "docs/REQUIREMENT_TRACEABILITY.md", "docs/ASSUMPTIONS.md"]
    if mode != "brd-only":
        docs.append("DESIGN_SYSTEM.md")
    for d in docs:
        check((root / d).is_file(), f"missing doc: {d}")

    screens = bp.get("screens", [])
    if screens and src.is_dir():
        for s in screens:
            f = src / "features" / s["feature"] / "screens" / f"{s['component']}.tsx"
            check(f.is_file(), f"{s['id']}: screen file missing ({f.relative_to(root)})")

        route_names = {s["component"][:-6] for s in screens}
        if navigation == "react-navigation":
            nav_file = src / "navigation" / "RootNavigator.tsx"
            if check(nav_file.is_file(), "src/navigation/RootNavigator.tsx missing"):
                registered = set(re.findall(r'name="(\w+)"', nav_file.read_text(encoding="utf-8")))
                for missing in sorted(route_names - registered):
                    check(False, f"screen not registered in navigation: {missing}")
                for orphan in sorted(registered - route_names):
                    check(False, f"route without blueprint screen: {orphan}")
            check((src / "navigation" / "types.ts").is_file(), "src/navigation/types.ts missing")
        elif navigation == "expo-router":
            base = next((p for p in (src / "app", root / "app") if p.is_dir()), None)
            if check(base is not None, "Expo Router route directory missing"):
                expected = {(f"({s['flow']})", kebab(s["component"][:-6]) + ".tsx") for s in screens}
                found = {
                    (p.parent.name, p.name)
                    for p in base.rglob("*.tsx")
                    if p.parent.name in ("(public)", "(app)") and not p.name.startswith("_")
                }
                for group, name in sorted(expected - found):
                    check(False, f"route file missing: {group}/{name}")
                for group, name in sorted(found - expected):
                    check(False, f"route file without blueprint screen: {group}/{name}")

    if src.is_dir():
        ts_files = [p for p in src.rglob("*") if p.suffix in (".ts", ".tsx")]
        for file in ts_files:
            rel = file.relative_to(src)
            layer, feature = classify(rel)
            text = file.read_text(encoding="utf-8", errors="replace")
            if layer != "core" or rel.parts[:2] != ("core", "network"):
                if API_RE.search(text):
                    check(False, f"API/network usage outside core/network (out of scope): {rel}")
            for spec in IMPORT_RE.findall(text):
                target = resolve_import(spec, file, src)
                if target is None:
                    continue
                t_layer, t_feature = classify(target)
                if layer in ("core", "shared") and t_layer in ("features", "navigation", "app"):
                    check(False, f"layer violation: {rel} imports {spec}")
                elif layer == "features":
                    if t_layer in ("navigation", "app"):
                        check(False, f"layer violation: {rel} imports {spec}")
                    elif t_layer == "features" and t_feature != feature and len(target.parts) > 2 and target.parts[2] != "index":
                        check(False, f"feature deep import: {rel} imports {spec} (use the feature index)")

        if mode == "brd-only":
            for s in screens:
                f = src / "features" / s["feature"] / "screens" / f"{s['component']}.tsx"
                if f.is_file():
                    text = f.read_text(encoding="utf-8", errors="replace")
                    if s.get("ui") != "implemented" and (re.search(r"return\s*\(?\s*<", text) or "StyleSheet" in text):
                        check(False, f"BRD-only placeholder contains UI: {f.relative_to(root)}")

    status = "FAIL" if fails else "PASS"
    if args.json:
        print(json.dumps({"status": status, "checks": checks, "fails": fails, "warns": warns}, indent=2))
    else:
        for w in warns:
            print(f"WARN: {w}")
        for f in fails:
            print(f"FAIL: {f}")
        print(f"{status}: {checks} checks, {len(fails)} failed, {len(warns)} warnings (structural only; run typecheck/lint/tests/builds separately)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
