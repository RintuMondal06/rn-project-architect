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

sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
from blueprint import FLOWS, build_layout, containers_of, expo_route_file, leaves_with_chain, route_name  # noqa: E402
from components import display_name, is_stub  # noqa: E402
from scaffold import strip_jsonc, unused_layout_packages  # noqa: E402

STATE_DIR = ".rn-architect"
NOOP_MARKER = "@rn-architect:monitoring-noop"
IMPORT_RE = re.compile(r"""(?:from|import)\s+['"]([^'"]+)['"]""")
# Raw transport belongs to core/api only; features call apiClient.
RAW_HTTP_RE = re.compile(r"\bfetch\s*\(|\baxios\b|XMLHttpRequest")
# Web-only packages (typical of Figma Make / React web code): they do not run in React Native.
WEB_ONLY_RE = re.compile(r"^(?:react-dom|lucide-react|framer-motion|motion/react|next|sonner|vaul|@radix-ui/.+|next/.+)$")
FOUNDATION = [
    "src/core/config/env.ts", "src/core/api/httpClient.ts", "src/core/api/apiClient.ts", "src/core/api/queryClient.ts",
    "src/core/errors/ErrorBoundary.tsx", "src/core/feedback/toast.ts", "src/core/session/sessionStore.ts",
    "src/core/storage/secureStorage.ts", "src/core/providers/AppProviders.tsx", "src/core/api/tokenRefresh.ts",
    "src/core/theme/useTheme.ts", "src/core/theme/palettes.ts", "src/core/monitoring/monitoring.ts",
    "jest.config.js", "jest.setup.ts", "metro.config.js", "src/types/svg.d.ts", "jest/svgMock.tsx",
    "src/core/theme/fonts.ts", "src/core/theme/useAppFonts.ts",
]
FOUNDATION_DEPS = [
    "axios", "zustand", "@tanstack/react-query", "react-native-toast-message", "react-native-safe-area-context",
    "react-native-svg", "react-native-svg-transformer",
]


def navigator_routes(bp: dict) -> set[str]:
    """Routes that wrap screens: tab/drawer containers and multi-screen stacks inside them."""
    names: set[str] = set()
    for flow in FLOWS:
        layout = build_layout(bp, flow)
        if layout is not None:
            names |= {c.route for c in containers_of(layout)}
            names |= {leaf.route for _, leaf in leaves_with_chain(layout) if leaf.is_stack}
    return names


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

    for rel in FOUNDATION:
        check((root / rel).is_file(), f"foundation file missing: {rel}")
    expo_app = "expo" in deps
    for dep in FOUNDATION_DEPS + (["expo-system-ui", "expo-font", "expo-asset"] if expo_app else ["react-native-asset"]):
        check(dep in deps, f"foundation dependency not installed: {dep}")
    for rel, marker, message in (
        ("metro.config.js", "react-native-svg-transformer", "metro.config.js does not use react-native-svg-transformer (SVG imports fail)"),
        ("jest.config.js", "svgMock", "jest.config.js does not map .svg imports to jest/svgMock.tsx"),
    ):
        if (root / rel).is_file():
            check(marker in (root / rel).read_text(encoding="utf-8", errors="replace"), message)
    if expo_app:
        check((root / "src/core/theme/fontAssets.ts").is_file(), "foundation file missing: src/core/theme/fontAssets.ts")
    else:
        rn_config = root / "react-native.config.js"
        check(rn_config.is_file() and "assets/fonts" in rn_config.read_text(encoding="utf-8", errors="replace"),
              "react-native.config.js must list ./src/assets/fonts/ (custom font linking)")
    fonts_ts = root / "src/core/theme/fonts.ts"
    families = re.search(r"FONT_FAMILIES[^=]*=\s*\{(.*?)\};", fonts_ts.read_text(encoding="utf-8")
                         if fonts_ts.is_file() else "", re.S)
    for family in re.findall(r"\w+:\s*'([^']+)'", families.group(1) if families else ""):
        check(any((root / "src/assets/fonts" / f"{family}{ext}").is_file() for ext in (".ttf", ".otf")),
              f"font family {family} set in fonts.ts but src/assets/fonts/{family}.ttf|.otf is missing")
    scripts = pkg.get("scripts", {})
    for name in ("typecheck", "lint", "test"):
        check(name in scripts, f"package.json script missing: {name}")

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

    # Firebase is the user's choice (blueprint `firebase`); monitoring keeps one API either way.
    rnfb = ["@react-native-firebase/app", "@react-native-firebase/crashlytics", "@react-native-firebase/analytics"]
    monitoring_text = "".join(
        f.read_text(encoding="utf-8", errors="replace") for f in (src / "core" / "monitoring").glob("*.ts")
    ) if (src / "core" / "monitoring").is_dir() else ""
    if bp and not isinstance(bp.get("firebase"), bool):
        warns.append("blueprint has no `firebase` choice (true|false): Firebase checks skipped")
    elif bp.get("firebase") is True:
        check((root / "firebase.json").is_file(), "foundation file missing: firebase.json")
        for dep in rnfb:
            check(dep in deps, f"foundation dependency not installed: {dep}")
        check(NOOP_MARKER not in monitoring_text,
              "firebase: true but core/monitoring is still the no-op version (run scaffold.py generate --refresh)")
    elif bp.get("firebase") is False:
        installed = [d for d in rnfb if d in deps]
        if installed:
            warns.append("firebase: false but installed (uninstall unless used): " + ", ".join(installed))
        check("@react-native-firebase" not in monitoring_text, "firebase: false but core/monitoring imports Firebase")

    docs = ["README.md", "ARCHITECTURE.md", "docs/SCREEN_INVENTORY.md", "docs/NAVIGATION_MAP.md",
            "docs/REQUIREMENT_TRACEABILITY.md", "docs/ASSUMPTIONS.md"]
    if mode != "brd-only":
        docs.append("DESIGN_SYSTEM.md")
    for d in docs:
        if check((root / d).is_file(), f"missing doc: {d}"):
            leak = re.search(r"\b(?:Container|Leaf)\(|^None$", (root / d).read_text(encoding="utf-8", errors="replace"), re.M)
            check(leak is None, f"{d}: generator output leaked into the document ({leak.group(0) if leak else ''})")

    screens = bp.get("screens", [])
    route_base: Path | None = None
    if screens and src.is_dir():
        for s in screens:
            f = src / "features" / s["feature"] / "screens" / f"{s['component']}.tsx"
            check(f.is_file(), f"{s['id']}: screen file missing ({f.relative_to(root)})")

        for package in unused_layout_packages(bp, deps) if navigation else []:
            warns.append(f"installed for a tab/drawer layout the blueprint does not have: {package}")
        route_names = {route_name(s) for s in screens} | navigator_routes(bp)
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
            route_base = next((p for p in (src / "app", root / "app") if p.is_dir()), None)
            if check(route_base is not None, "Expo Router route directory missing"):
                expected = {expo_route_file(bp, s) for s in screens}
                found = {
                    p.relative_to(route_base).as_posix()
                    for p in route_base.rglob("*.tsx")
                    if p.relative_to(route_base).parts[0] in ("(public)", "(app)") and not p.name.startswith("_")
                }
                for name in sorted(expected - found):
                    check(False, f"route file missing: {name}")
                for name in sorted(found - expected):
                    check(False, f"route file without blueprint screen: {name}")

    if src.is_dir():
        # Expo Router may live in a root-level app/ folder: check it as the `app` layer too.
        roots = [(src, None)] + ([(route_base, "app")] if route_base is not None and src not in route_base.parents else [])
        for base, forced_layer in roots:
            for file in (p for p in base.rglob("*") if p.suffix in (".ts", ".tsx")):
                rel = file.relative_to(base)
                layer, feature = (forced_layer, None) if forced_layer else classify(rel)
                text = file.read_text(encoding="utf-8", errors="replace")
                is_test = "__tests__" in rel.parts or ".test." in file.name
                if not is_test and rel.parts[:2] != ("core", "api") and RAW_HTTP_RE.search(text):
                    check(False, f"raw HTTP outside core/api (use apiClient): {rel}")
                for spec in IMPORT_RE.findall(text):
                    if WEB_ONLY_RE.match(spec):
                        check(False, f"web-only import in a React Native app: {rel} imports {spec}")
                        continue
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

        # Figma modes: "implemented" must be real UI; screens the user selected are tracked until done.
        if mode != "brd-only":
            for s in screens:
                if s.get("ui") == "implemented" and is_stub(root, s):
                    check(False, f"{s['id']}: ui is implemented but the screen is still the generated placeholder")
            state_path = root / STATE_DIR / "state.json"
            state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
            chosen = set((state.get("components") or {}).get("selected", []))
            left = [display_name(s) for s in screens if s["id"] in chosen and s.get("ui") != "implemented"]
            if left:
                warns.append(f"selected screens not implemented yet ({len(left)}): " + ", ".join(left))
            elif not chosen and "generate" in state.get("done", []):
                warns.append("Figma mode: no screens selected for the components phase yet (`scaffold.py screens`)")

            # Screen chrome (skill references/architecture.md): shared container, navigator-owned status bar.
            has_screen = (src / "shared" / "components" / "Screen.tsx").is_file()
            if not has_screen and any(s.get("ui") == "implemented" for s in screens):
                warns.append("build the screen container first (figma-to-code build order step 4): "
                             "src/shared/components/Screen.tsx missing")
            for file in sorted(p for p in (src / "features").glob("*/screens/**/*") if p.suffix in (".ts", ".tsx")):
                text = file.read_text(encoding="utf-8", errors="replace")
                rel = file.relative_to(root)
                if "<StatusBar" in text:
                    warns.append(f"set per-screen status bar via navigator options (architecture.md Screen chrome): {rel}")
                if has_screen and re.search(r"import\s[^;]*\b(?:SafeAreaView|KeyboardAvoidingView)\b", text):
                    warns.append(f"compose the shared Screen container: {rel}")

        # Placeholders (no approved design, ui != implemented) must not invent UI, in every mode.
        for s in screens:
            f = src / "features" / s["feature"] / "screens" / f"{s['component']}.tsx"
            if f.is_file() and s.get("ui", "placeholder") != "implemented":
                text = f.read_text(encoding="utf-8", errors="replace")
                if re.search(r"return\s*\(?\s*<", text) or "StyleSheet" in text:
                    check(False, f"placeholder screen contains UI (set ui: implemented only from a design): {f.relative_to(root)}")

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
