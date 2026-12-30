#!/usr/bin/env python3
"""Validate OpenSpec contracts, placeholder hygiene, and GitHub workflow hardening."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_SPECS = (
    "skill-authoring-standard",
    "executable-verification",
    "sig-drift-tracker",
    "distribution-and-install",
    "devops-ci-cd",
)

FORBIDDEN_PLACEHOLDERS = (
    "[TU_" + "USUARIO_GITHUB]",
    "[NOMBRE_" + "REPO]",
    "<" + "owner>/<" + "repo>",
    "github.com/" + "OWNER/REPO",
)

SCANNABLE_EXTS = {
    ".md",
    ".yml",
    ".yaml",
    ".json",
    ".jsonc",
    ".toml",
    ".sh",
    ".ps1",
    ".py",
    ".blood",
}

SKIP_DIRS = {
    ".git",
    "__pycache__",
    "node_modules",
    "dist",
    ".blood",
    ".agents",
    ".claude",
    ".cursor",
    ".opencode",
    ".gemini",
}
PINNED_USES_RE = re.compile(r"^\s*-?\s*uses:\s*([^\s#]+)")
SHA_REF_RE = re.compile(r"@[0-9a-f]{40}$")
TASK_ID_RE = re.compile(r"-\s+\[[ xX]\]\s+`T\d{2}`")


def read_utf8(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def check_openspec(errors: list[str]) -> None:
    blood_version_file = ROOT / "BLOOD_VERSION"
    if not blood_version_file.is_file():
        errors.append("Missing root BLOOD_VERSION file.")
        return
    blood_version = read_utf8(blood_version_file).strip()
    if not re.match(r"^v\d+\.\d+\.\d+$", blood_version):
        errors.append(f"BLOOD_VERSION '{blood_version}' does not match vX.Y.Z.")

    project_md = ROOT / "openspec" / "project.md"
    if not project_md.is_file():
        errors.append("Missing openspec/project.md.")
    else:
        content = read_utf8(project_md)
        for token in ("LfJohnVo/bloodproof", "https://github.com/LfJohnVo/bloodproof", blood_version):
            if token not in content:
                errors.append(f"openspec/project.md must reference '{token}'.")

    for spec_name in REQUIRED_SPECS:
        spec_path = ROOT / "openspec" / "specs" / spec_name / "spec.md"
        if not spec_path.is_file():
            errors.append(f"Missing required spec: {spec_path.relative_to(ROOT)}")
            continue
        text = read_utf8(spec_path)
        if not re.search(r"\b(MUST|SHALL)\b", text):
            errors.append(f"{spec_path.relative_to(ROOT)} lacks RFC 2119 MUST/SHALL requirements.")
        scenarios = re.findall(r"^####\s+Scenario:", text, flags=re.MULTILINE)
        if len(scenarios) < 2:
            errors.append(f"{spec_path.relative_to(ROOT)} must contain at least 2 '#### Scenario:' blocks.")
        if "**WHEN**" not in text or "**THEN**" not in text:
            errors.append(f"{spec_path.relative_to(ROOT)} scenarios must include **WHEN** and **THEN** clauses.")

    changes_root = ROOT / "openspec" / "changes"
    if not changes_root.is_dir():
        errors.append("Missing openspec/changes directory.")
        return
    change_dirs = sorted(p for p in changes_root.iterdir() if p.is_dir())
    if not change_dirs:
        errors.append("No change directories found under openspec/changes/.")
        return
    for change_dir in change_dirs:
        for fname in ("proposal.md", "design.md", "tasks.md"):
            fpath = change_dir / fname
            if not fpath.is_file():
                errors.append(f"Missing change artifact: {fpath.relative_to(ROOT)}")
        tasks_path = change_dir / "tasks.md"
        if tasks_path.is_file():
            tasks_text = read_utf8(tasks_path)
            task_matches = TASK_ID_RE.findall(tasks_text)
            if not task_matches:
                errors.append(f"{tasks_path.relative_to(ROOT)} must list atomic tasks (`T01`..).")
            elif change_dir.name == "001-bootstrap-blood-skills" and len(task_matches) < 10:
                errors.append(
                    f"{tasks_path.relative_to(ROOT)} must list >= 10 atomic tasks (found {len(task_matches)})."
                )


def check_placeholders(errors: list[str]) -> None:
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() not in SCANNABLE_EXTS and path.name not in {"CODEOWNERS", "LICENSE", "BLOOD_VERSION"}:
            continue
        try:
            text = read_utf8(path)
        except UnicodeDecodeError:
            continue
        for marker in FORBIDDEN_PLACEHOLDERS:
            if marker in text:
                errors.append(f"Unresolved placeholder '{marker}' found in {path.relative_to(ROOT)}")


# A `permissions` mapping with everything nested in it, or the `permission-…` input of an action.
# Comments and blank lines don't end the mapping, and YAML allows quotes around a key.
PERMISSIONS_RE = re.compile(r"^( +)[\"']?permission.*(?:\n(?:\1 +.*|[ \t]*(?:#.*)?$))*", re.MULTILINE)
WRITE_RE = re.compile(r"""^[^#\n]*:\s*(["']?)write\1\s*(?:[,}#]|$)""", re.MULTILINE)  # a comment grants nothing


def toolchain_jobs_with_write(text: str) -> list[str]:
    """Jobs that run a downloaded Blood toolchain while holding a write permission."""
    end = r"[ \t]*(?:#.*)?$"  # a YAML key may carry a comment
    all_jobs = re.split(rf"^jobs:{end}", text, maxsplit=1, flags=re.MULTILINE)[-1]
    jobs = re.split(rf"^  (?=[\w-]+:{end})", all_jobs, flags=re.MULTILINE)
    return [
        job.partition(":")[0]
        for job in jobs
        if "install-blood-ci.sh" in job and any(WRITE_RE.search(block.group()) for block in PERMISSIONS_RE.finditer(job))
    ]


def check_workflows(errors: list[str]) -> None:
    wf_dir = ROOT / ".github" / "workflows"
    if not wf_dir.is_dir():
        errors.append("Missing .github/workflows directory.")
        return
    workflows = sorted(wf_dir.glob("*.yml")) + sorted(wf_dir.glob("*.yaml"))
    if not workflows:
        errors.append("No workflow files found under .github/workflows/.")
        return

    for wf in workflows:
        text = read_utf8(wf)
        rel = wf.relative_to(ROOT)
        if not re.search(r"^permissions:\s*\{\s*\}\s*$", text, flags=re.MULTILINE):
            errors.append(f"{rel} must declare top-level 'permissions: {{}}'.")
        if "write-all" in text:
            errors.append(f"{rel} must not use 'write-all' permissions.")
        for job in toolchain_jobs_with_write(text):
            errors.append(f"{rel}: job '{job}' runs a downloaded toolchain, so it must not hold a write permission.")
        for lineno, line in enumerate(text.splitlines(), start=1):
            match = PINNED_USES_RE.match(line)
            if not match:
                continue
            ref = match.group(1)
            if ref.startswith("./"):
                continue
            if not SHA_REF_RE.search(ref):
                errors.append(f"{rel}:{lineno} action '{ref}' is not pinned to a 40-char commit SHA.")


def main() -> int:
    errors: list[str] = []
    check_openspec(errors)
    check_placeholders(errors)
    check_workflows(errors)

    if errors:
        print("OpenSpec & governance validation FAILED:")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("OpenSpec & governance validation PASSED (0 errors).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
