"""Components phase (Figma modes): which screens get UI, chosen by the user, and resumable progress.

State lives in the project, so any session can resume:
  .rn-architect/blueprint.json  screens[].ui            placeholder | implemented
  .rn-architect/state.json      components.selected     screen ids the user chose, in build order
                                components.authorised   selected ids without a complete frame (user-approved inferred UI)
  design/inventory.json         screens.<id>.frame      Figma frame name shown next to the screen (optional)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

STATE_DIR = ".rn-architect"
BUILDABLE = ("figma-designed",)
NEEDS_APPROVAL = ("partial", "inferred")
STUB_RE = re.compile(r"//\s*TODO: Implement[^\n]*\n\s*return null;")


def display_name(screen: dict) -> str:
    """`OrderDetailsScreen` -> `Order Details`: the name the user picks from."""
    base = re.sub(r"Screen$", "", screen["component"]) or screen["component"]
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", base)


def load(project: Path) -> tuple[dict, dict, dict]:
    bp = json.loads((project / STATE_DIR / "blueprint.json").read_text(encoding="utf-8"))
    state_path = project / STATE_DIR / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {"done": []}
    inv_path = project / "design" / "inventory.json"
    try:
        inventory = json.loads(inv_path.read_text(encoding="utf-8")) if inv_path.exists() else {}
    except json.JSONDecodeError:
        inventory = {}
    return bp, state, inventory


def save(project: Path, bp: dict | None = None, state: dict | None = None) -> None:
    if bp is not None:
        (project / STATE_DIR / "blueprint.json").write_text(json.dumps(bp, indent=2) + "\n", encoding="utf-8")
    if state is not None:
        (project / STATE_DIR / "state.json").write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def ordered_screens(bp: dict) -> list[dict]:
    """Build order: feature by feature (blueprint order), screens in blueprint order inside a feature."""
    rank = {f["id"]: i for i, f in enumerate(bp["features"])}
    return sorted(bp["screens"], key=lambda s: (rank.get(s["feature"], len(rank)), bp["screens"].index(s)))


def screen_file(project: Path, screen: dict) -> Path:
    return project / "src" / "features" / screen["feature"] / "screens" / f"{screen['component']}.tsx"


def is_stub(project: Path, screen: dict) -> bool:
    path = screen_file(project, screen)
    return path.is_file() and STUB_RE.search(path.read_text(encoding="utf-8", errors="replace")) is not None


def frame_of(inventory: dict, screen: dict) -> str:
    entry = (inventory.get("screens") or {}).get(screen["id"]) or {}
    return entry.get("frame", "-") if isinstance(entry, dict) else "-"


def resolve(bp: dict, names: list[str]) -> tuple[list[dict], list[str]]:
    """Match what the user typed (screen name, component or id; case and spaces ignored) to screens."""
    key = lambda v: re.sub(r"[\s_-]+", "", v).lower()  # noqa: E731
    index: dict[str, dict] = {}
    for s in bp["screens"]:
        for alias in (display_name(s), s["component"], s["id"]):
            index.setdefault(key(alias), s)
    found, unknown = [], []
    for name in names:
        s = index.get(key(name))
        if s is None:
            unknown.append(name)
        elif s not in found:
            found.append(s)
    return found, unknown


def selected_ids(state: dict) -> list[str]:
    return list((state.get("components") or {}).get("selected", []))


def pending(bp: dict, state: dict) -> list[dict]:
    chosen = set(selected_ids(state))
    return [s for s in ordered_screens(bp) if s["id"] in chosen and s.get("ui", "placeholder") != "implemented"]


# ---------------------------------------------------------------- commands (called from scaffold.py)

def cmd_screens(project: Path) -> int:
    bp, state, inventory = load(project)
    if bp.get("mode") == "brd-only":
        print("brd-only mode: no components phase (every screen stays a placeholder)")
        return 0
    feature_names = {f["id"]: f.get("name", f["id"]) for f in bp["features"]}
    chosen = set(selected_ids(state))
    groups = (
        ("Ready to build (complete Figma frame)", BUILDABLE),
        ("Needs your OK: frame incomplete, missing states would be inferred", NEEDS_APPROVAL),
        ("No design: stays a placeholder", ("not-provided",)),
    )
    n = 0
    for title, statuses in groups:
        rows = [s for s in ordered_screens(bp) if s.get("design", "not-provided") in statuses]
        if not rows:
            continue
        print(f"\n{title}:")
        for s in rows:
            n += 1
            ui = "implemented" if s.get("ui") == "implemented" else ("selected" if s["id"] in chosen else "-")
            print(f"  {n:>2}. {display_name(s):<24} feature: {feature_names.get(s['feature'], s['feature']):<18} "
                  f"frame: {frame_of(inventory, s):<22} [{ui}]")
    print("\nChoose with: scaffold.py select PROJECT <screen name>... | --all")
    return 0


def cmd_select(project: Path, names: list[str], select_all: bool, authorise_inferred: bool) -> int:
    bp, state, _ = load(project)
    if bp.get("mode") == "brd-only":
        print("FAIL: brd-only mode has no components phase")
        return 1
    if select_all:
        screens = [s for s in ordered_screens(bp) if s.get("design") in BUILDABLE]
        unknown: list[str] = []
    else:
        screens, unknown = resolve(bp, names)
    if unknown:
        print("FAIL: no screen named " + ", ".join(repr(u) for u in unknown) + " (see `scaffold.py screens`)")
        return 1
    no_design = [display_name(s) for s in screens if s.get("design", "not-provided") not in BUILDABLE + NEEDS_APPROVAL]
    if no_design:
        print("FAIL: no design for " + ", ".join(no_design) + ": these stay placeholders")
        return 1
    inferred = [s for s in screens if s.get("design") in NEEDS_APPROVAL]
    if inferred and not authorise_inferred:
        print("FAIL: incomplete frames, UI would be partly inferred: " + ", ".join(display_name(s) for s in inferred)
              + ". Ask the user; rerun with --authorise-inferred only if they agree.")
        return 1
    if not screens:
        print("FAIL: nothing selected")
        return 1
    # A new choice replaces the unfinished picks; screens already implemented stay in the selection (progress history).
    previous = state.get("components") or {}
    done = {s["id"] for s in bp["screens"] if s["id"] in previous.get("selected", []) and s.get("ui") == "implemented"}
    ids = [s["id"] for s in ordered_screens(bp) if s in screens or s["id"] in done]
    authorised = set(previous.get("authorised", [])) & done | {s["id"] for s in inferred}
    state["components"] = {"selected": ids, "authorised": sorted(authorised)}
    save(project, state=state)
    print(f"selected {len(ids)}: " + ", ".join(display_name(s) for s in ordered_screens(bp) if s["id"] in ids))
    print_progress(bp, state)
    return 0


def cmd_implemented(project: Path, names: list[str]) -> int:
    bp, state, _ = load(project)
    screens, unknown = resolve(bp, names)
    if unknown:
        print("FAIL: no screen named " + ", ".join(repr(u) for u in unknown))
        return 1
    chosen = set(selected_ids(state))
    for s in screens:
        if s["id"] not in chosen:
            print(f"FAIL: {display_name(s)} was not selected by the user (`scaffold.py select` first)")
            return 1
        if not screen_file(project, s).is_file() or is_stub(project, s):
            print(f"FAIL: {display_name(s)}: {screen_file(project, s).relative_to(project)} is still the generated placeholder")
            return 1
    for s in screens:
        s["ui"] = "implemented"
    save(project, bp=bp)
    print("implemented: " + ", ".join(display_name(s) for s in screens))
    print_progress(bp, state)
    return 0


def print_progress(bp: dict, state: dict) -> None:
    ids = selected_ids(state)
    if not ids:
        print("components: no screens selected yet; run `scaffold.py screens`, show the list to the user, then `select`")
        return
    left = pending(bp, state)
    print(f"components: {len(ids) - len(left)}/{len(ids)} selected screens implemented")
    if left:
        feature = left[0]["feature"]
        batch = [display_name(s) for s in left if s["feature"] == feature]
        print(f"next batch (feature {feature}): " + ", ".join(batch))
        rest = [display_name(s) for s in left if s["feature"] != feature]
        if rest:
            print("then: " + ", ".join(rest))
    else:
        print("selection complete: `scaffold.py mark PROJECT components`, or select more screens")


def unfinished_for_mark(project: Path) -> list[str]:
    """Selected screens not implemented yet (blocks `mark components`)."""
    bp, state, _ = load(project)
    return [display_name(s) for s in pending(bp, state)]
