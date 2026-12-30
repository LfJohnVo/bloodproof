#!/usr/bin/env python3
"""Generate or verify compatibility.json, badges/blood-compat.json, skills-manifest.json, and README.md matrix."""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import importlib.util
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
README_PATH = ROOT / "README.md"
COMPAT_PATH = ROOT / "compatibility.json"
BADGE_PATH = ROOT / "badges" / "blood-compat.json"
MANIFEST_PATH = ROOT / "skills-manifest.json"
BLOOD_VERSION_PATH = ROOT / "BLOOD_VERSION"
GITIGNORE_PATH = ROOT / ".gitignore"

START_MARKER = "<!-- BLOOD_COMPAT_MATRIX:START -->"
END_MARKER = "<!-- BLOOD_COMPAT_MATRIX:END -->"
REPO_SLUG = "LfJohnVo/bloodproof"
REPO_URL = "https://github.com/LfJohnVo/bloodproof"

_VS_SPEC = importlib.util.spec_from_file_location("validate_skills", Path(__file__).parent / "validate-skills.py")
assert _VS_SPEC and _VS_SPEC.loader
_VS_MOD = importlib.util.module_from_spec(_VS_SPEC)
_VS_SPEC.loader.exec_module(_VS_MOD)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def is_ignored(relative: Path) -> bool:
    """Tell whether .gitignore, which holds only plain names and globs, leaves out this file."""
    if not GITIGNORE_PATH.is_file():
        return False
    for line in GITIGNORE_PATH.read_text(encoding="utf-8").splitlines():
        pattern = line.strip()
        if not pattern or pattern.startswith("#"):
            continue
        parts = relative.parts[:-1] if pattern.endswith("/") else relative.parts
        if any(fnmatch.fnmatchcase(part, pattern.rstrip("/")) for part in parts):
            return True
    return False


def sha256_dir(directory: Path) -> str:
    """Hash a skill's files, except those that running an example leaves behind."""
    h = hashlib.sha256()
    entries = sorted(
        (p.relative_to(directory).as_posix(), p)
        for p in directory.rglob("*")
        if p.is_file() and not is_ignored(p.relative_to(directory))
    )
    for rel, path in entries:
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update(path.read_bytes().replace(b"\r\n", b"\n"))
        h.update(b"\0")
    return h.hexdigest()


def load_existing_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def load_results(path: Path) -> dict[str, Any]:
    results = json.loads(path.read_text(encoding="utf-8"))
    skills = results.get("skills") if isinstance(results, dict) else None
    if not isinstance(skills, dict) or not all(isinstance(info, dict) for info in skills.values()):
        raise ValueError(f"{path} doesn't list a result for each skill.")
    return results


def build_artifacts(
    blood_version: str,
    results: dict[str, Any] | None,
    sig_dir: Path | None,
    touch_timestamp: bool,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], str]:
    results_data = results or {}
    existing_compat = load_existing_json(COMPAT_PATH)
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    verified_at = now_utc if (touch_timestamp or not existing_compat.get("verified_at_utc")) else str(existing_compat["verified_at_utc"])
    if existing_compat.get("verified_blood_version") != blood_version or results is not None:
        verified_at = now_utc

    std_sig_sha = str(results_data.get("std_sig_sha256") or existing_compat.get("std_sig_sha256", "pending-ci-run"))
    pkg_sig_sha = str(results_data.get("pkg_sig_sha256") or existing_compat.get("pkg_sig_sha256", "pending-ci-run"))
    if sig_dir:
        if (sig_dir / "std.sig").is_file():
            std_sig_sha = sha256_file(sig_dir / "std.sig")
        if (sig_dir / "pkg.sig").is_file():
            pkg_sig_sha = sha256_file(sig_dir / "pkg.sig")

    compat_skills: dict[str, Any] = {}
    manifest_skills: list[dict[str, Any]] = []
    overall_pass = True

    skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())
    for sd in skill_dirs:
        skill_md = sd / "SKILL.md"
        raw = skill_md.read_text(encoding="utf-8")
        fm, _ = _VS_MOD.parse_frontmatter(raw)
        meta = fm.get("metadata", {})
        name = str(fm["name"])
        tokens = _VS_MOD.estimate_tokens(raw)
        examples = [e.strip() for e in str(meta.get("examples", "")).split(",") if e.strip()]
        anchors = [a.strip() for a in str(meta.get("sig-anchors", "")).split(",") if a.strip()]

        existing_skill = existing_compat.get("skills", {}).get(name, {})
        res_skill = results_data.get("skills", {}).get(name, {})
        if res_skill:
            status = str(res_skill.get("status", "verified-baseline"))
        elif existing_compat.get("verified_blood_version") == blood_version and existing_skill.get("status") in {"pass", "fail"}:
            status = str(existing_skill["status"])
        else:
            status = "verified-baseline"
        if status == "fail":
            overall_pass = False

        compat_skills[name] = {
            "status": status,
            "verified_version": str(meta.get("verified-blood-version", blood_version)),
            "examples": len(examples),
            "tokens": tokens,
            "token_budget": int(meta.get("token-budget", 1800)),
            "sig_anchors": len(anchors),
        }

        manifest_skills.append(
            {
                "name": name,
                "version": str(meta.get("version", "0.1.0")),
                "description": str(fm.get("description", "")),
                "verified_blood_version": str(meta.get("verified-blood-version", blood_version)),
                "path": f"skills/{name}",
                "url": f"{REPO_URL}/tree/main/skills/{name}",
                "tokens": tokens,
                "sha256": sha256_dir(sd),
                "sig_anchors": anchors,
                "examples": examples,
            }
        )

    compat = {
        "repository": REPO_SLUG,
        "verified_blood_version": blood_version,
        "verified_at_utc": verified_at,
        "std_sig_sha256": std_sig_sha,
        "pkg_sig_sha256": pkg_sig_sha,
        "workflow_url": f"{REPO_URL}/actions/workflows/blood-drift-watch.yml",
        "skills": compat_skills,
    }

    statuses = [info["status"] for info in compat_skills.values()]
    if any(s == "fail" for s in statuses):
        badge_msg = f"Drift on {blood_version}"
        badge_color = "red"
    elif statuses and all(s == "pass" for s in statuses):
        badge_msg = f"Verified {blood_version}"
        badge_color = "brightgreen"
    else:
        badge_msg = f"Baseline {blood_version}"
        badge_color = "blue"

    badge = {
        "schemaVersion": 1,
        "label": "Blood Toolchain",
        "message": badge_msg,
        "color": badge_color,
    }

    manifest = {
        "schema_version": "1.0",
        "repository": REPO_SLUG,
        "catalog_url": REPO_URL,
        "install_command": f"npx skills add {REPO_SLUG}",
        "verified_blood_version": blood_version,
        "generated_at_utc": verified_at,
        "skills": manifest_skills,
    }

    table_lines = [
        START_MARKER,
        "| Skill | Status | Verified Blood | `.blood` Examples | `SKILL.md` Budget | `.sig` Anchors |",
        "| :--- | :--- | :--- | :---: | :---: | :---: |",
    ]
    for name, info in compat_skills.items():
        if info["status"] == "pass":
            status_cell = "✅ Pass"
        elif info["status"] == "fail":
            status_cell = "⚠️ Fail"
        else:
            status_cell = "✅ Baseline"
        table_lines.append(
            f"| [`{name}`](skills/{name}/SKILL.md) | {status_cell} | `{info['verified_version']}` "
            f"| {info['examples']} | {info['tokens']} / {info['token_budget']} tok | {info['sig_anchors']} |"
        )
    table_lines.append("")
    table_lines.append(
        f"> **Pinned baseline:** `{blood_version}` · **Last matrix sync (UTC):** `{verified_at}` · "
        f"[Drift Watch Workflow]({REPO_URL}/actions/workflows/blood-drift-watch.yml)"
    )
    table_lines.append(END_MARKER)

    return compat, badge, manifest, "\n".join(table_lines)


def inject_readme_matrix(readme_text: str, matrix_block: str) -> str:
    pattern = re.compile(rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}", flags=re.DOTALL)
    if not pattern.search(readme_text):
        raise ValueError(f"README.md missing markers {START_MARKER} / {END_MARKER}.")
    return pattern.sub(matrix_block, readme_text, count=1)


def bump_blood_version(old_ver: str, new_ver: str) -> None:
    if not re.match(r"^v\d+\.\d+\.\d+$", new_ver):
        raise ValueError(f"Invalid Blood version tag: {new_ver!r}")
    BLOOD_VERSION_PATH.write_text(f"{new_ver}\n", encoding="utf-8", newline="\n")
    project_md = ROOT / "openspec" / "project.md"
    if project_md.is_file():
        proj_text = project_md.read_text(encoding="utf-8")
        proj_text = proj_text.replace(old_ver, new_ver)
        project_md.write_text(proj_text, encoding="utf-8", newline="\n")
    for skill_md in sorted(SKILLS_DIR.glob("*/SKILL.md")):
        txt = skill_md.read_text(encoding="utf-8")
        updated = re.sub(
            r'(verified-blood-version:\s*")[^"]+(")',
            rf"\g<1>{new_ver}\g<2>",
            txt,
        )
        if updated != txt:
            skill_md.write_text(updated, encoding="utf-8", newline="\n")
    for manifest in sorted(SKILLS_DIR.glob("*/examples/*/package.blood")):
        txt = manifest.read_text(encoding="utf-8")
        updated = re.sub(r'^(\s*toolchain:\s*")[^"]+(")', rf"\g<1>{new_ver[1:]}\g<2>", txt, flags=re.MULTILINE)
        if updated != txt:
            manifest.write_text(updated, encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Update or verify LfJohnVo/bloodproof compatibility artifacts.")
    parser.add_argument("--check", action="store_true", help="Verify artifacts match without writing.")
    parser.add_argument("--results", type=Path, default=None, help="Optional verification-results.json path.")
    parser.add_argument("--sig-dir", type=Path, default=None, help="Optional share/skill directory for SHA-256.")
    parser.add_argument("--bump-blood-version", default=None, help="Atomically bump BLOOD_VERSION, openspec/project.md, SKILL.md verified-blood-version, and the toolchain pin of every example.")
    parser.add_argument("--touch-timestamp", action="store_true", help="Force updating verified_at_utc.")
    args = parser.parse_args()

    # Before the bump, so that results nobody can read leave every file as it was.
    results = load_results(args.results) if args.results else None
    old_version = BLOOD_VERSION_PATH.read_text(encoding="utf-8").strip()
    if args.bump_blood_version and not args.check:
        bump_blood_version(old_version, args.bump_blood_version)

    blood_version = BLOOD_VERSION_PATH.read_text(encoding="utf-8").strip()
    compat, badge, manifest, matrix_block = build_artifacts(
        blood_version, results, args.sig_dir, args.touch_timestamp
    )

    expected_compat = json.dumps(compat, indent=2) + "\n"
    expected_badge = json.dumps(badge, indent=2) + "\n"
    expected_manifest = json.dumps(manifest, indent=2) + "\n"
    current_readme = README_PATH.read_text(encoding="utf-8")
    expected_readme = inject_readme_matrix(current_readme, matrix_block)

    if args.check:
        stale: list[str] = []
        for path, expected in (
            (COMPAT_PATH, expected_compat),
            (BADGE_PATH, expected_badge),
            (MANIFEST_PATH, expected_manifest),
            (README_PATH, expected_readme),
        ):
            if not path.is_file() or path.read_text(encoding="utf-8") != expected:
                stale.append(str(path.relative_to(ROOT)))
        if stale:
            print("Compatibility matrix sync check FAILED. Stale files:")
            for s in stale:
                print(f"  - {s}")
            print("Run: python3 scripts/update-compat-matrix.py")
            return 1
        print("Compatibility matrix sync check PASSED (all artifacts synchronized).")
        return 0

    BADGE_PATH.parent.mkdir(parents=True, exist_ok=True)
    COMPAT_PATH.write_text(expected_compat, encoding="utf-8", newline="\n")
    BADGE_PATH.write_text(expected_badge, encoding="utf-8", newline="\n")
    MANIFEST_PATH.write_text(expected_manifest, encoding="utf-8", newline="\n")
    README_PATH.write_text(expected_readme, encoding="utf-8", newline="\n")
    print(f"Updated compatibility.json, badges/blood-compat.json, skills-manifest.json, and README.md for {blood_version}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
