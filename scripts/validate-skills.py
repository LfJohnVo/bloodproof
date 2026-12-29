#!/usr/bin/env python3
"""Validate Agent Skills frontmatter, token budgets, structure, links, examples, and .sig anchors."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"

EXPECTED_REPO = "https://github.com/LfJohnVo/type-o"
EXPECTED_AUTHOR = "LfJohnVo"
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#]+)(?:#[^)]*)?\)")
REQUIRED_METADATA_KEYS = (
    "author",
    "repository",
    "version",
    "verified-blood-version",
    "token-budget",
    "sig-anchors",
    "examples",
)
REQUIRED_SECTIONS = (
    "When to Use & Prerequisite",
    "Core Rules",
    "Canonical Pattern",
    "Agent Guardrails (Anti-Shortcuts)",
    "Verification Loop",
    "Progressive Disclosure Index",
)

FRONTMATTER_MAX_TOKENS = 80
FRONTMATTER_MAX_DESC_CHARS = 320
SKILL_WARN_TOKENS = 1500
SKILL_HARD_TOKENS = 1800
SKILL_HARD_LINES = 220
REF_HARD_TOKENS = 2500


def estimate_tokens(text: str) -> int:
    """Deterministic conservative BPE-like token estimator (zero dependencies)."""
    chunks = re.findall(r"[A-Za-z0-9_]+|[^\sA-Za-z0-9_]", text)
    if not chunks:
        return 0
    char_est = int(len(text) / 3.6) + 1
    chunk_est = int(len(chunks) * 0.92) + 1
    return max(char_est, chunk_est)


def _strip_quotes(val: str) -> str:
    val = val.strip()
    if not val:
        return val
    if val[0] in ('"', "'"):
        quote = val[0]
        if len(val) < 2 or val[-1] != quote:
            raise ValueError(f"Unbalanced quote in YAML scalar: {val!r}")
        return val[1:-1]
    if val[0] in ("[", "{"):
        raise ValueError(f"Unsupported or malformed YAML flow collection scalar: {val!r}")
    if val.endswith(('"', "'")):
        raise ValueError(f"Unexpected trailing quote in YAML scalar: {val!r}")
    return val


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse minimal YAML frontmatter supporting flat scalars and nested metadata mapping."""
    if not text.startswith("---\n"):
        raise ValueError("Missing starting '---' YAML frontmatter delimiter.")
    end_idx = text.find("\n---\n", 4)
    if end_idx == -1:
        raise ValueError("Missing closing '---' YAML frontmatter delimiter.")
    raw = text[4:end_idx]
    body = text[end_idx + 5 :]

    data: dict[str, Any] = {}
    current_map: str | None = None
    for lineno, line in enumerate(raw.splitlines(), start=2):
        if not line.strip() or line.strip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        if indent == 0:
            if ":" not in line:
                raise ValueError(f"Frontmatter line {lineno} missing ':': {line}")
            key, val = line.split(":", 1)
            key = key.strip()
            val = val.strip()
            if val == "":
                data[key] = {}
                current_map = key
            else:
                data[key] = _strip_quotes(val)
                current_map = None
        elif indent >= 2 and current_map is not None:
            if ":" not in line:
                raise ValueError(f"Frontmatter nested line {lineno} missing ':': {line}")
            subkey, subval = line.strip().split(":", 1)
            data[current_map][subkey.strip()] = _strip_quotes(subval)
        else:
            raise ValueError(f"Unexpected indentation at frontmatter line {lineno}: {line}")
    return data, body


def load_sig_corpus(sig_dir: Path) -> str:
    parts: list[str] = []
    for fname in ("std.sig", "pkg.sig"):
        fpath = sig_dir / fname
        if fpath.is_file():
            parts.append(fpath.read_text(encoding="utf-8", errors="replace"))
    if not parts:
        raise FileNotFoundError(f"No std.sig or pkg.sig found in {sig_dir}")
    return "\n".join(parts)


def anchor_exists(anchor: str, corpus: str) -> bool:
    """Check whether an anchor symbol (exact or qualified suffix) appears in .sig corpus."""
    escaped = re.escape(anchor)
    if re.search(rf"(?<![A-Za-z0-9_.]){escaped}(?![A-Za-z0-9_])", corpus):
        return True
    parts = anchor.split(".")
    if len(parts) > 1:
        leaf = re.escape(parts[-1])
        parent = re.escape(parts[-2])
        if re.search(rf"(?<![A-Za-z0-9_]){parent}\.{leaf}(?![A-Za-z0-9_])", corpus):
            return True
    return False


def display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve()))
    except ValueError:
        return str(path)


def validate_relative_links(md_path: Path, skill_dir: Path, errors: list[str]) -> None:
    text = md_path.read_text(encoding="utf-8")
    # Strip fenced code blocks to avoid false positives on syntax examples.
    stripped = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    for target in LINK_RE.findall(stripped):
        target = target.strip()
        if not target or target.startswith(("http://", "https://", "mailto:", "file://")):
            continue
        resolved = (md_path.parent / target).resolve()
        try:
            resolved.relative_to(skill_dir.resolve())
        except ValueError:
            errors.append(f"{display_path(md_path)}: link '{target}' escapes skill directory.")
            continue
        if not resolved.exists():
            errors.append(f"{display_path(md_path)}: broken relative link '{target}'.")


def validate_skill(
    skill_dir: Path,
    check_tokens: bool,
    check_structure: bool,
    sig_corpus: str | None,
    errors: list[str],
    warnings: list[str],
) -> dict[str, Any]:
    skill_md = skill_dir / "SKILL.md"
    info: dict[str, Any] = {"name": skill_dir.name, "tokens": 0, "lines": 0}
    if not skill_md.is_file():
        errors.append(f"{display_path(skill_dir)}: missing SKILL.md.")
        return info

    raw_text = skill_md.read_text(encoding="utf-8")
    line_count = len(raw_text.splitlines())
    total_tokens = estimate_tokens(raw_text)
    info["tokens"] = total_tokens
    info["lines"] = line_count

    try:
        fm, body = parse_frontmatter(raw_text)
    except ValueError as exc:
        errors.append(f"{display_path(skill_md)}: {exc}")
        return info

    name = str(fm.get("name", ""))
    desc = str(fm.get("description", ""))
    compat = str(fm.get("compatibility", ""))
    allowed = str(fm.get("allowed-tools", ""))
    lic = str(fm.get("license", ""))
    meta = fm.get("metadata")

    if not name or not NAME_RE.match(name) or len(name) > 64:
        errors.append(f"{display_path(skill_md)}: invalid 'name' ({name!r}).")
    elif name != skill_dir.name:
        errors.append(f"{display_path(skill_md)}: 'name' ({name}) must match folder name ({skill_dir.name}).")

    if not desc:
        errors.append(f"{display_path(skill_md)}: missing 'description'.")
    elif len(desc) > FRONTMATTER_MAX_DESC_CHARS:
        errors.append(
            f"{display_path(skill_md)}: description length {len(desc)} exceeds {FRONTMATTER_MAX_DESC_CHARS} chars."
        )

    fm_tokens = estimate_tokens(f"{name}\n{desc}")
    if check_tokens and fm_tokens > FRONTMATTER_MAX_TOKENS:
        errors.append(
            f"{display_path(skill_md)}: frontmatter discovery tokens {fm_tokens} exceed {FRONTMATTER_MAX_TOKENS}."
        )

    if lic != "MIT":
        errors.append(f"{display_path(skill_md)}: license must be 'MIT' (got {lic!r}).")
    if not compat or len(compat) > 500:
        errors.append(f"{display_path(skill_md)}: 'compatibility' must be present and <= 500 chars.")
    if not allowed:
        errors.append(f"{display_path(skill_md)}: missing 'allowed-tools'.")

    if not isinstance(meta, dict):
        errors.append(f"{display_path(skill_md)}: 'metadata' mapping is required.")
        return info

    for key in REQUIRED_METADATA_KEYS:
        if not str(meta.get(key, "")).strip():
            errors.append(f"{display_path(skill_md)}: missing metadata.{key}.")

    if meta.get("author") != EXPECTED_AUTHOR:
        errors.append(f"{display_path(skill_md)}: metadata.author must be '{EXPECTED_AUTHOR}'.")
    if meta.get("repository") != EXPECTED_REPO:
        errors.append(f"{display_path(skill_md)}: metadata.repository must be '{EXPECTED_REPO}'.")

    if check_tokens:
        if total_tokens > SKILL_HARD_TOKENS:
            errors.append(
                f"{display_path(skill_md)}: {total_tokens} tokens exceeds hard limit {SKILL_HARD_TOKENS}. Move detail to references/."
            )
        elif total_tokens > SKILL_WARN_TOKENS:
            warnings.append(
                f"{display_path(skill_md)}: {total_tokens} tokens exceeds target {SKILL_WARN_TOKENS} (hard limit {SKILL_HARD_TOKENS})."
            )
        if line_count > SKILL_HARD_LINES:
            errors.append(
                f"{display_path(skill_md)}: {line_count} lines exceeds hard limit {SKILL_HARD_LINES}."
            )

    if check_structure:
        for heading in REQUIRED_SECTIONS:
            if heading not in body:
                errors.append(f"{display_path(skill_md)}: missing required section '{heading}'.")
        if "blood map --sig" not in body and "std.sig" not in body:
            errors.append(f"{display_path(skill_md)}: must instruct agents to verify signatures via blood map --sig or std.sig.")

        validate_relative_links(skill_md, skill_dir, errors)

        refs_dir = skill_dir / "references"
        if refs_dir.is_dir():
            for ref_md in sorted(refs_dir.glob("*.md")):
                ref_text = ref_md.read_text(encoding="utf-8")
                ref_tokens = estimate_tokens(ref_text)
                if check_tokens and ref_tokens > REF_HARD_TOKENS:
                    errors.append(
                        f"{display_path(ref_md)}: {ref_tokens} tokens exceeds limit {REF_HARD_TOKENS}."
                    )
                validate_relative_links(ref_md, skill_dir, errors)

        examples = [item.strip() for item in str(meta.get("examples", "")).split(",") if item.strip()]
        if not examples:
            errors.append(f"{display_path(skill_md)}: metadata.examples must list at least one example path.")
        for ex in examples:
            ex_dir = (skill_dir / ex).resolve()
            if not ex_dir.is_dir():
                errors.append(f"{display_path(skill_md)}: example directory '{ex}' does not exist.")
                continue
            pkg_file = ex_dir / "package.blood"
            if not pkg_file.is_file():
                errors.append(f"{display_path(ex_dir)}: missing package.blood.")
            else:
                pkg_text = pkg_file.read_text(encoding="utf-8")
                if "Package {" not in pkg_text:
                    errors.append(f"{display_path(pkg_file)}: missing 'Package {{' manifest block.")
            blood_files = sorted(ex_dir.rglob("*.blood"))
            has_test = False
            for bf in blood_files:
                bt = bf.read_text(encoding="utf-8")
                if re.search(r'^\s*(test|verify)\s+"', bt, flags=re.MULTILINE):
                    has_test = True
                    break
            if not has_test:
                errors.append(f"{display_path(ex_dir)}: no executable 'test \"...\"' or 'verify \"...\"' blocks found.")

    if sig_corpus is not None:
        anchors = [item.strip() for item in str(meta.get("sig-anchors", "")).split(",") if item.strip()]
        for anchor in anchors:
            if not anchor_exists(anchor, sig_corpus):
                errors.append(
                    f"{display_path(skill_md)}: sig-anchor '{anchor}' not found in std.sig or pkg.sig."
                )

    info["fm_tokens"] = fm_tokens
    info["anchors"] = [a.strip() for a in str(meta.get("sig-anchors", "")).split(",") if a.strip()]
    return info


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate LfJohnVo/type-o Agent Skills.")
    parser.add_argument("--check-tokens", action="store_true", help="Enforce token and line budgets.")
    parser.add_argument("--check-structure", action="store_true", help="Enforce 6 sections, links, and examples.")
    parser.add_argument("--sig-dir", type=Path, default=None, help="Directory containing std.sig and pkg.sig.")
    args = parser.parse_args()

    check_tokens = args.check_tokens or (not args.check_structure and args.sig_dir is None)
    check_structure = args.check_structure or (not args.check_tokens and args.sig_dir is None)

    sig_corpus: str | None = None
    if args.sig_dir is not None:
        sig_corpus = load_sig_corpus(args.sig_dir)

    if not SKILLS_DIR.is_dir():
        print("Missing skills/ directory.")
        return 1

    skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
    if not skill_dirs:
        print("No skill directories found under skills/.")
        return 1

    errors: list[str] = []
    warnings: list[str] = []
    infos: list[dict[str, Any]] = []

    for sd in skill_dirs:
        infos.append(validate_skill(sd, check_tokens, check_structure, sig_corpus, errors, warnings))

    print("Skill validation summary:")
    for item in infos:
        print(
            f"  - {item['name']}: {item['tokens']} tokens, {item['lines']} lines, "
            f"frontmatter={item.get('fm_tokens', 0)} tokens, anchors={len(item.get('anchors', []))}"
        )

    if warnings:
        print("Warnings:")
        for w in warnings:
            print(f"  ! {w}")

    if errors:
        print("Skill validation FAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1

    print(f"Skill validation PASSED ({len(infos)} skills, {len(warnings)} warnings).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
