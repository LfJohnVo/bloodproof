#!/usr/bin/env python3
"""Compare std.sig and pkg.sig between Blood releases and map impact to skills."""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"

# Reuse frontmatter parser and anchor matcher from validate-skills.py
_VS_SPEC = importlib.util.spec_from_file_location("validate_skills", Path(__file__).parent / "validate-skills.py")
assert _VS_SPEC and _VS_SPEC.loader
_VS_MOD = importlib.util.module_from_spec(_VS_SPEC)
_VS_SPEC.loader.exec_module(_VS_MOD)


def read_sig_bundle(sig_dir: Path, blood_bin: str | None = None) -> dict[str, str]:
    bundle: dict[str, str] = {}
    for name in ("std.sig", "pkg.sig"):
        p = sig_dir / name
        if p.is_file():
            bundle[name] = p.read_text(encoding="utf-8", errors="replace")
    if not bundle and blood_bin:
        proc = subprocess.run([blood_bin, "map", "--sig"], capture_output=True, text=True, check=False)
        if proc.returncode == 0 and proc.stdout.strip():
            bundle["combined.sig"] = proc.stdout
    return bundle


def extract_signatures(text: str) -> dict[str, str]:
    """Extract canonical symbol->signature lines for diffing."""
    sigs: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("//") or line.startswith("#"):
            continue
        match = re.match(r"^(?:pub\s+)?(?:fn|type|struct|enum|service|trait|mod|module|effect|derive)\s+([A-Za-z0-9_.:]+)", line)
        if match:
            sigs[match.group(1)] = line
        else:
            sigs[line] = line
    return sigs


def collect_skill_anchors() -> dict[str, list[str]]:
    mapping: dict[str, list[str]] = {}
    for skill_md in sorted(SKILLS_DIR.glob("*/SKILL.md")):
        fm, _ = _VS_MOD.parse_frontmatter(skill_md.read_text(encoding="utf-8"))
        meta = fm.get("metadata", {})
        anchors = [a.strip() for a in str(meta.get("sig-anchors", "")).split(",") if a.strip()]
        mapping[skill_md.parent.name] = anchors
    return mapping


def compute_diff(
    prev_dir: Path,
    next_dir: Path,
    prev_ver: str,
    next_ver: str,
    prev_blood_bin: str | None = None,
    next_blood_bin: str | None = None,
) -> dict[str, Any]:
    prev_bundle = read_sig_bundle(prev_dir, prev_blood_bin)
    next_bundle = read_sig_bundle(next_dir, next_blood_bin)
    if not prev_bundle:
        raise RuntimeError(f"Could not recover baseline signatures from {prev_dir} (prev_blood_bin={prev_blood_bin!r}).")
    if not next_bundle:
        raise RuntimeError(f"Could not recover candidate signatures from {next_dir} (next_blood_bin={next_blood_bin!r}).")

    prev_text = "\n".join(prev_bundle.values())
    next_text = "\n".join(next_bundle.values())

    prev_sigs = extract_signatures(prev_text)
    next_sigs = extract_signatures(next_text)

    added = sorted(k for k in next_sigs if k not in prev_sigs)
    removed = sorted(k for k in prev_sigs if k not in next_sigs)
    modified = sorted(k for k in prev_sigs if k in next_sigs and prev_sigs[k] != next_sigs[k])

    anchors_by_skill = collect_skill_anchors()
    impacted_skills: dict[str, list[dict[str, str]]] = {}

    for skill, anchors in anchors_by_skill.items():
        hits: list[dict[str, str]] = []
        for anchor in anchors:
            was_present = _VS_MOD.anchor_exists(anchor, prev_text)
            is_present = _VS_MOD.anchor_exists(anchor, next_text)
            if was_present and not is_present:
                hits.append({"anchor": anchor, "change": "removed", "detail": f"Absent in {next_ver}"})
            elif not is_present:
                hits.append({"anchor": anchor, "change": "missing", "detail": f"Missing in both {prev_ver} and {next_ver}"})
            else:
                for mod_sym in modified:
                    if anchor in mod_sym or mod_sym in anchor:
                        hits.append(
                            {
                                "anchor": anchor,
                                "change": "modified",
                                "detail": f"`{prev_sigs[mod_sym]}` -> `{next_sigs[mod_sym]}`",
                            }
                        )
                        break
        if hits:
            impacted_skills[skill] = hits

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
        "",
    ]
    if report["impacted_skills"]:
        lines.extend(
            [
                "#### Impacted Skills",
                "",
                "| Skill | Anchor | Change | Detail |",
                "| :--- | :--- | :--- | :--- |",
            ]
        )
        for skill, hits in sorted(report["impacted_skills"].items()):
            for hit in hits:
                lines.append(f"| `{skill}` | `{hit['anchor']}` | `{hit['change']}` | {hit['detail']} |")
        lines.append("")

    if report["removed"]:
        lines.extend(["#### Removed Signatures (sample)", "", "```diff"])
        for sig in report["removed"][:20]:
            lines.append(f"- {sig}")
        lines.extend(["```", ""])

    if report["modified"]:
        lines.extend(["#### Modified Signatures (sample)", "", "```diff"])
        for item in report["modified"][:20]:
            lines.append(f"- {item['before']}")
            lines.append(f"+ {item['after']}")
        lines.extend(["```", ""])

    return "\n".join(lines) + "\n"


def run_self_test() -> int:
    anchors_by_skill = collect_skill_anchors()
    all_anchors = sorted({a for vals in anchors_by_skill.values() for a in vals})
    if not all_anchors:
        print("SELF-TEST FAILED: No sig-anchors found across skills.")
        return 1

    with tempfile.TemporaryDirectory() as tmp:
        prev_dir = Path(tmp) / "prev"
        next_dir = Path(tmp) / "next"
        prev_dir.mkdir()
        next_dir.mkdir()

        std_lines = [f"pub fn {a}() -> ()" for a in all_anchors if a.startswith(("std.", "Tasks."))]
        pkg_lines = [f"pub mod {a}" for a in all_anchors if not a.startswith(("std.", "Tasks."))]

        (prev_dir / "std.sig").write_text("\n".join(std_lines) + "\n", encoding="utf-8", newline="\n")
        (prev_dir / "pkg.sig").write_text("\n".join(pkg_lines) + "\n", encoding="utf-8", newline="\n")

        # Clean run: identical .sig files -> zero impacted skills.
        (next_dir / "std.sig").write_text("\n".join(std_lines) + "\n", encoding="utf-8", newline="\n")
        (next_dir / "pkg.sig").write_text("\n".join(pkg_lines) + "\n", encoding="utf-8", newline="\n")
        clean_report = compute_diff(prev_dir, next_dir, "v0.0.26", "v0.0.26")
        if clean_report["counts"]["impacted_skills"] != 0:
            print(f"SELF-TEST FAILED: Expected 0 impacted skills on clean diff, got {clean_report['impacted_skills']}")
            return 1

        # Breaking run: remove otel from pkg.sig -> must flag blood-backend-api.
        broken_pkg = [line for line in pkg_lines if line.strip() != "pub mod otel"]
        (next_dir / "pkg.sig").write_text("\n".join(broken_pkg) + "\n", encoding="utf-8", newline="\n")
        broken_report = compute_diff(prev_dir, next_dir, "v0.0.26", "v0.0.27")
        if "blood-backend-api" not in broken_report["impacted_skills"]:
            print("SELF-TEST FAILED: Expected 'blood-backend-api' to be impacted when otel is removed.")
            return 1
        md = render_markdown(broken_report)
        if "otel" not in md or "removed" not in md:
            print("SELF-TEST FAILED: Markdown drift report missing expected removal detail.")
            return 1

    print(
        f"sig-diff.py self-test PASSED ({len(all_anchors)} anchors verified; "
        "clean diff=0 impacted, breaking diff flagged blood-backend-api)."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Diff Blood std.sig/pkg.sig bundles and map skill impact.")
    parser.add_argument("--prev", type=Path, help="Previous share/skill directory.")
    parser.add_argument("--next", type=Path, help="Candidate share/skill directory.")
    parser.add_argument("--prev-version", default="prev")
    parser.add_argument("--next-version", default="next")
    parser.add_argument("--prev-blood-bin", default=None, help="Baseline blood binary for fallback 'blood map --sig'.")
    parser.add_argument("--next-blood-bin", default=None, help="Candidate blood binary for fallback 'blood map --sig'.")
    parser.add_argument("--blood-bin", default=None, help="Deprecated alias for --next-blood-bin.")
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument("--md-out", type=Path, default=None)
    parser.add_argument("--self-test", action="store_true", help="Run synthetic drift self-test.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    if not args.prev or not args.next:
        parser.error("--prev and --next are required unless --self-test is used.")

    next_bin = args.next_blood_bin or args.blood_bin
    report = compute_diff(
        args.prev,
        args.next,
        args.prev_version,
        args.next_version,
        prev_blood_bin=args.prev_blood_bin,
        next_blood_bin=next_bin,
    )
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
