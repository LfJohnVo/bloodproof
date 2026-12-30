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

EXPECTED_REPO = "https://github.com/LfJohnVo/bloodproof"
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

# Claims the pinned toolchain refutes. A skill that repeats one sends agents to a path that
# does not exist or to syntax that does not compile.
KNOWN_WRONG = (
    ("~/.blood/share/skill", "official installs keep signatures in ~/.blood/default/share/skill"),
    ('verify "', 'Blood has no `verify "..."` item; executable checks are `test "..."` blocks'),
    ("#[test]", 'Blood has no `#[test]` attribute; executable checks are `test "..."` blocks'),
)
# A fence closes with the same character, at least as many times, and nothing after it. Markdown
# runs a block that never closes to the end of the file.
BLOOD_FENCE_RE = re.compile(
    r"^[ \t]*(?P<fence>(?P<tick>`{3,})|~{3,})[ \t]*blood(?![\w-])(?(tick)[^`\n]*|[^\n]*)\n"
    r"(?P<code>.*?)"
    r"(?:^[ \t]*(?P=fence)(?(tick)`*|~*)[ \t]*$|\Z)",
    re.DOTALL | re.MULTILINE | re.IGNORECASE,
)
# BLOOD_FENCE_RE can't read a block whose fence follows a quote or list marker.
MARKED_FENCE_RE = re.compile(
    r"^[ \t]*(?:(?:>|[-*+]|\d+[.)])[ \t]*)+(?:`{3,}|~{3,})[ \t]*blood(?![\w-])[^`\n]*$",
    re.MULTILINE | re.IGNORECASE,
)

SIG_FILES = ("std.sig", "pkg.sig")
# A .sig file holds one definition per line: `shareable service std.sys.Fs default ...`. The first
# dotted name is the symbol, whatever words come before it: a release may add a kind or modifier.
SIG_LINE_RE = re.compile(r"^(?!impl\b)(?:[a-z]+\s+)+([A-Za-z_]\w*(?:\.\w+)+)")
# A public name in prose or code. The lookbehind leaves out paths such as `docs/std.md`.
SYMBOL_RE = re.compile(r"(?<![\w./@-])(?:std|http|sql|pg|otel|verify|tls|crypto)(?:\.[A-Za-z_]\w*)+")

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


def index_signatures(text: str) -> dict[str, str]:
    """Map each public symbol to its .sig line. An `impl` line names no symbol, so it is its own key."""
    sigs: dict[str, str] = {}
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        match = SIG_LINE_RE.match(line)
        key = match.group(1) if match else line
        sigs[key] = f"{sigs[key]}\n{line}" if key in sigs else line
    return sigs


def load_signatures(sig_dir: Path) -> dict[str, str]:
    """Index std.sig and pkg.sig; raises FileNotFoundError when either is missing."""
    return index_signatures("\n".join((sig_dir / name).read_text(encoding="utf-8") for name in SIG_FILES))


def symbol_exists(symbol: str, sigs: dict[str, str]) -> bool:
    """Whether `symbol` is a definition, a namespace that holds one, or a variant of a public enum."""
    if symbol in sigs or any(name.startswith(f"{symbol}.") for name in sigs):
        return True
    owner, _, variant = symbol.rpartition(".")
    line = sigs.get(owner, "")
    return f"enum {owner}" in line and re.search(rf"[{{,]\s*{variant}\s*[,({{}}]", line) is not None


def cited_symbols(text: str) -> list[str]:
    return sorted({name for name in SYMBOL_RE.findall(text) if not name.endswith(".sig")})


def split_list(value: Any) -> list[str]:
    return [item.strip() for item in str(value or "").split(",") if item.strip()]


def skill_docs(skill_dir: Path) -> list[Path]:
    return [skill_dir / "SKILL.md", *sorted((skill_dir / "references").glob("*.md"))]


def taught_symbols(skill_dir: Path) -> list[str]:
    """The skill's sig-anchors plus every std/pkg name its text cites."""
    fm, _ = parse_frontmatter((skill_dir / "SKILL.md").read_text(encoding="utf-8"))
    symbols = set(split_list(fm.get("metadata", {}).get("sig-anchors")))
    for md_path in skill_docs(skill_dir):
        symbols.update(cited_symbols(md_path.read_text(encoding="utf-8")))
    return sorted(symbols)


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


def check_known_wrong(md_path: Path, text: str, errors: list[str]) -> None:
    for wrong, reason in KNOWN_WRONG:
        if wrong in text:
            errors.append(f"{display_path(md_path)}: `{wrong}` is wrong: {reason}.")


def strip_indentation(code: str) -> str:
    return "\n".join(line.strip() for line in code.splitlines())


def is_excerpt(parts: list[str], source: str) -> bool:
    """Whether the whole lines of every part are in `source`, in this order."""
    source, position = f"\n{source}\n", 0
    for part in parts:
        position = source.find(f"\n{part}\n", position)
        if position < 0:
            return False
        position += len(part) + 1  # the line break after this part may start the next one
    return True


def check_blood_snippets(md_path: Path, text: str, example_dirs: list[Path], errors: list[str]) -> None:
    """Require every ```blood block to be copied from one example file that CI compiles.

    A block may skip code at a blank line, but its parts must keep the order of that file.
    """
    sources = [
        strip_indentation(source.read_text(encoding="utf-8"))
        for ex_dir in example_dirs
        for source in sorted(ex_dir.rglob("*.blood"))
    ]
    for fence in MARKED_FENCE_RE.findall(text):
        errors.append(f"{display_path(md_path)}: start this Blood fence on a line of its own, not in a quote: {fence.strip()}")
    for block in BLOOD_FENCE_RE.finditer(text):
        parts = re.split(r"\n{2,}", strip_indentation(block["code"]).strip("\n"))
        if not any(is_excerpt(parts, source) for source in sources):
            code = " ".join(block["code"].split())
            errors.append(f"{display_path(md_path)}: Blood snippet is not an excerpt of one example file: {code[:120]}")


def check_anchor_coverage(md_path: Path, text: str, anchors: list[str], errors: list[str]) -> None:
    """Every cited std/pkg name must be an anchor, sit under one, or be a namespace that holds one."""
    for symbol in cited_symbols(text):
        # Blood writes types and services in UpperCamel. One of those needs an anchor of its own:
        # `std.sys.Env.Test` says nothing about `std.sys.Env`.
        is_namespace = symbol.rpartition(".")[2].islower()
        if not any(f"{symbol}.".startswith(f"{a}.") or (is_namespace and a.startswith(f"{symbol}.")) for a in anchors):
            errors.append(f"{display_path(md_path)}: `{symbol}` is not covered by metadata.sig-anchors.")


def check_example_manifest(ex_dir: Path, blood_version: str, errors: list[str]) -> None:
    pkg_file = ex_dir / "package.blood"
    if not pkg_file.is_file():
        errors.append(f"{display_path(ex_dir)}: missing package.blood.")
        return
    # A comment or a string may name a field, and a URL in a string holds `//`.
    # Drop comments, and leave each string's position in `strings` in its place.
    strings: list[str] = []

    def set_aside(match: re.Match[str]) -> str:
        if match[0].startswith("//"):
            return ""
        strings.append(match[0][1:-1])
        return f'"{len(strings) - 1}"'

    pkg_text = re.sub(r'"(?:\\.|[^"\\\n])*"|//.*', set_aside, pkg_file.read_text(encoding="utf-8"))
    if "Package {" not in pkg_text:
        errors.append(f"{display_path(pkg_file)}: missing 'Package {{' manifest block.")
        return

    # Drop nested Dep/Grant blocks, so only the package's own fields count.
    own_fields = pkg_text.partition("Package {")[2]
    while (reduced := re.sub(r"\{[^{}]*\}", "", own_fields)) != own_fields:
        own_fields = reduced
    if not re.search(r"(?<![A-Za-z_])caps:\s*\[", own_fields):
        errors.append(
            f"{display_path(pkg_file)}: declare explicit 'caps' (use `caps: []` for none); "
            "a local package without them gets every host capability."
        )
    own_strings = {key: strings[int(at)] for key, at in re.findall(r'(?<![A-Za-z_])(version|toolchain):\s*"(\d+)"', own_fields)}
    if not own_strings.get("version"):
        errors.append(f"{display_path(pkg_file)}: declare a 'version'.")
    pin = blood_version.removeprefix("v")
    if own_strings.get("toolchain") != pin:
        errors.append(f"{display_path(pkg_file)}: pin `toolchain: \"{pin}\"`, the skill's verified-blood-version.")
    if re.search(r"\bsource:\s*\.(Blood|Git)\b", pkg_text) and not (ex_dir / "package.lock").is_file():
        errors.append(f"{display_path(ex_dir)}: fetched dependencies need a committed package.lock (`blood pkg lock`).")


def validate_skill(
    skill_dir: Path,
    check_tokens: bool,
    check_structure: bool,
    sigs: dict[str, str] | None,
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

    anchors = split_list(meta.get("sig-anchors"))
    if check_structure:
        for heading in REQUIRED_SECTIONS:
            if heading not in body:
                errors.append(f"{display_path(skill_md)}: missing required section '{heading}'.")
        if "blood map --sig" not in body and "std.sig" not in body:
            errors.append(f"{display_path(skill_md)}: must instruct agents to verify signatures via blood map --sig or std.sig.")

        examples = split_list(meta.get("examples"))
        example_dirs = [skill_dir / ex for ex in examples]
        validate_relative_links(skill_md, skill_dir, errors)
        check_known_wrong(skill_md, raw_text, errors)
        check_blood_snippets(skill_md, body, example_dirs, errors)
        check_anchor_coverage(skill_md, raw_text, anchors, errors)

        for ref_md in skill_docs(skill_dir)[1:]:
            ref_text = ref_md.read_text(encoding="utf-8")
            ref_tokens = estimate_tokens(ref_text)
            if check_tokens and ref_tokens > REF_HARD_TOKENS:
                errors.append(f"{display_path(ref_md)}: {ref_tokens} tokens exceeds limit {REF_HARD_TOKENS}.")
            validate_relative_links(ref_md, skill_dir, errors)
            check_known_wrong(ref_md, ref_text, errors)
            check_blood_snippets(ref_md, ref_text, example_dirs, errors)
            check_anchor_coverage(ref_md, ref_text, anchors, errors)

        if not examples:
            errors.append(f"{display_path(skill_md)}: metadata.examples must list at least one example path.")
        for pkg_file in sorted(skill_dir.glob("examples/*/package.blood")):
            rel = pkg_file.parent.relative_to(skill_dir).as_posix()
            if rel not in examples:
                errors.append(f"{display_path(skill_md)}: '{rel}' is not listed in metadata.examples, so CI never runs it.")
        for ex, ex_dir in zip(examples, example_dirs):
            if not ex_dir.is_dir():
                errors.append(f"{display_path(skill_md)}: example directory '{ex}' does not exist.")
                continue
            check_example_manifest(ex_dir, str(meta.get("verified-blood-version", "")), errors)
            sources = (bf.read_text(encoding="utf-8") for bf in ex_dir.rglob("*.blood"))
            if not any(re.search(r'^\s*test\s+"', text, flags=re.MULTILINE) for text in sources):
                errors.append(f"{display_path(ex_dir)}: no executable 'test \"...\"' blocks found.")

    if sigs is not None:
        for anchor in anchors:
            if not symbol_exists(anchor, sigs):
                errors.append(f"{display_path(skill_md)}: sig-anchor '{anchor}' not found in std.sig or pkg.sig.")
        for md_path in skill_docs(skill_dir):
            for symbol in cited_symbols(md_path.read_text(encoding="utf-8")):
                if symbol not in anchors and not symbol_exists(symbol, sigs):
                    errors.append(f"{display_path(md_path)}: `{symbol}` not found in std.sig or pkg.sig.")

    info["fm_tokens"] = fm_tokens
    info["anchors"] = anchors
    return info


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate LfJohnVo/bloodproof Agent Skills.")
    parser.add_argument("--check-tokens", action="store_true", help="Enforce token and line budgets.")
    parser.add_argument("--check-structure", action="store_true", help="Enforce 6 sections, links, and examples.")
    parser.add_argument("--sig-dir", type=Path, default=None, help="Directory containing std.sig and pkg.sig.")
    args = parser.parse_args()

    check_tokens = args.check_tokens or (not args.check_structure and args.sig_dir is None)
    check_structure = args.check_structure or (not args.check_tokens and args.sig_dir is None)

    sigs = load_signatures(args.sig_dir) if args.sig_dir is not None else None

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
        infos.append(validate_skill(sd, check_tokens, check_structure, sigs, errors, warnings))
    if check_structure:
        readme = ROOT / "README.md"
        compiled = [pkg.parent for pkg in sorted(SKILLS_DIR.glob("*/examples/*/package.blood"))]
        check_blood_snippets(readme, readme.read_text(encoding="utf-8"), compiled, errors)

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
