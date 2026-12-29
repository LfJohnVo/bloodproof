#!/usr/bin/env python3
"""Compare std.sig and pkg.sig between Blood releases and map impact to skills."""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"

# A report ends up in an issue or PR body, next to up to 20,000 characters of logs. GitHub
# refuses a body over 65,536 characters, so the impacted skills share a fixed number of lines.
MAX_LINE_CHARS = 300
MAX_DIFF_LINES = 120

# Reuse the .sig index and symbol lookup from validate-skills.py
_VS_SPEC = importlib.util.spec_from_file_location("validate_skills", Path(__file__).parent / "validate-skills.py")
assert _VS_SPEC and _VS_SPEC.loader
_VS_MOD = importlib.util.module_from_spec(_VS_SPEC)
_VS_SPEC.loader.exec_module(_VS_MOD)


def collect_taught_symbols() -> dict[str, list[str]]:
    """Per skill: its sig-anchors plus every std/pkg name its text cites."""
    return {
        skill_md.parent.name: _VS_MOD.taught_symbols(skill_md.parent) for skill_md in sorted(SKILLS_DIR.glob("*/SKILL.md"))
    }


def reaches(changed: str, taught: str, sigs: dict[str, str]) -> bool:
    """Whether a change to one symbol reaches a taught one: the same symbol, its owner, or a member.

    Members count only when the taught symbol is a definition. `http` is a mere namespace, and
    a skill that names it does not depend on everything inside.
    """
    return f"{taught}.".startswith(f"{changed}.") or (taught in sigs and changed.startswith(f"{taught}."))


def signature_lines(symbol: str, sigs: dict[str, str]) -> str:
    """The symbol's own .sig line or, for a namespace, the lines of its members."""
    return sigs.get(symbol) or "\n".join(sigs[name] for name in sorted(sigs) if name.startswith(f"{symbol}."))


def skill_impact(
    taught: list[str], changed: dict[str, str], prev_sigs: dict[str, str], next_sigs: dict[str, str]
) -> list[dict[str, str]]:
    hits: dict[str, str] = {}
    for symbol in taught:
        if not _VS_MOD.symbol_exists(symbol, next_sigs):
            hits[symbol] = "removed" if _VS_MOD.symbol_exists(symbol, prev_sigs) else "missing"
        hits.update({name: change for name, change in changed.items() if reaches(name, symbol, prev_sigs)})
    impact = [
        {
            "symbol": name,
            "change": hits[name],
            "before": signature_lines(name, prev_sigs),
            "after": next_sigs.get(name, ""),
        }
        for name in sorted(hits)
    ]
    # One removed namespace can have more members than the Markdown report has room for, so it goes last.
    return sorted(impact, key=lambda hit: hit["before"].count("\n"))


def compute_diff(
    prev_dir: Path,
    next_dir: Path,
    prev_ver: str,
    next_ver: str,
    taught: dict[str, list[str]] | None = None,
) -> dict[str, Any]:
    prev_sigs = _VS_MOD.load_signatures(prev_dir)
    next_sigs = _VS_MOD.load_signatures(next_dir)
    if taught is None:
        taught = collect_taught_symbols()

    added = sorted(k for k in next_sigs if k not in prev_sigs)
    removed = sorted(k for k in prev_sigs if k not in next_sigs)
    modified = sorted(k for k in prev_sigs if k in next_sigs and prev_sigs[k] != next_sigs[k])

    changed = {**dict.fromkeys(removed, "removed"), **dict.fromkeys(modified, "modified")}
    impact = {skill: skill_impact(symbols, changed, prev_sigs, next_sigs) for skill, symbols in taught.items()}
    impacted_skills = {skill: hits for skill, hits in impact.items() if hits}

    return {
        "prev_version": prev_ver,
        "next_version": next_ver,
        "counts": {
            "added": len(added),
            "removed": len(removed),
            "modified": len(modified),
            "impacted_skills": len(impacted_skills),
        },
        "added": [next_sigs[k] for k in added[:50]],
        "removed": [prev_sigs[k] for k in removed[:50]],
        "modified": [{"symbol": k, "before": prev_sigs[k], "after": next_sigs[k]} for k in modified[:50]],
        "impacted_skills": impacted_skills,
    }


def render_markdown(report: dict[str, Any]) -> str:
    c = report["counts"]
    lines = [
        f"### Signature Drift Summary: `{report['prev_version']}` -> `{report['next_version']}`",
        "",
        f"- **Added:** {c['added']}",
        f"- **Removed:** {c['removed']}",
        f"- **Modified:** {c['modified']}",
        f"- **Impacted Skills:** {c['impacted_skills']}",
    ]
    impacted = report["impacted_skills"]
    for skill, hits in sorted(impacted.items()):
        changes: list[str] = []
        for hit in hits:
            before = hit["before"] or f"{hit['symbol']} ({hit['change']})"
            changes += [f"- {line}" for line in before.splitlines()] + [f"+ {line}" for line in hit["after"].splitlines()]
        limit = MAX_DIFF_LINES // len(impacted)
        shown = [line if len(line) <= MAX_LINE_CHARS else f"{line[:MAX_LINE_CHARS]}…" for line in changes[:limit]]
        if len(changes) > limit:
            shown.append(f"# {len(changes) - limit} more lines in the JSON report")
        lines += ["", f"#### Impacted: `{skill}` ({len(hits)})", "", "```diff", *shown, "```"]
    return "\n".join(lines) + "\n"


def run_self_test() -> int:
    """Drop every otel symbol from a made-up release: only blood-backend-api teaches them."""
    taught = collect_taught_symbols()
    # A bare name such as `pg` is a namespace: it exists through its members.
    names = {name if "." in name else f"{name}.member" for symbols in taught.values() for name in symbols}
    lines = [f"const {name}: u64 = 0" for name in sorted(names)]
    with tempfile.TemporaryDirectory() as tmp:
        prev_dir, next_dir = Path(tmp) / "prev", Path(tmp) / "next"
        for folder, kept in ((prev_dir, lines), (next_dir, [line for line in lines if " otel" not in line])):
            folder.mkdir()
            (folder / "std.sig").write_text("\n".join(kept) + "\n", encoding="utf-8", newline="\n")
            (folder / "pkg.sig").write_text("", encoding="utf-8")
        clean = compute_diff(prev_dir, prev_dir, "v0.0.26", "v0.0.26", taught)["impacted_skills"]
        broken = compute_diff(prev_dir, next_dir, "v0.0.26", "v0.0.27", taught)["impacted_skills"]

    if clean or list(broken) != ["blood-backend-api"]:
        print(f"SELF-TEST FAILED: a clean diff hit {list(clean)}; removing otel hit {list(broken)}.")
        return 1
    print(f"sig-diff.py self-test PASSED ({len(lines)} symbols watched; removing otel hits only blood-backend-api).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Diff Blood std.sig/pkg.sig bundles and map skill impact.")
    parser.add_argument("--prev", type=Path, help="Previous share/skill directory.")
    parser.add_argument("--next", type=Path, help="Candidate share/skill directory.")
    parser.add_argument("--prev-version", default="prev")
    parser.add_argument("--next-version", default="next")
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument("--md-out", type=Path, default=None)
    parser.add_argument("--self-test", action="store_true", help="Run synthetic drift self-test.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    if not args.prev or not args.next:
        parser.error("--prev and --next are required unless --self-test is used.")

    report = compute_diff(args.prev, args.next, args.prev_version, args.next_version)
    md = render_markdown(report)

    if args.json_out:
        args.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    if args.md_out:
        args.md_out.write_text(md, encoding="utf-8", newline="\n")
    if not args.md_out:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
