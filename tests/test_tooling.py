"""Pure stdlib unit tests for LfJohnVo/bloodproof validation, drift diffing, and matrix tooling."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"
README = (ROOT / "README.md").read_text(encoding="utf-8")
DRIFT_WATCH = (ROOT / ".github/workflows/blood-drift-watch.yml").read_text(encoding="utf-8")
POWERSHELL = shutil.which("powershell") or shutil.which("pwsh")


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


vs = load_module("validate_skills_test_mod", SCRIPTS_DIR / "validate-skills.py")
sd = load_module("sig_diff_test_mod", SCRIPTS_DIR / "sig-diff.py")
ucm = load_module("update_compat_matrix_test_mod", SCRIPTS_DIR / "update-compat-matrix.py")
vo = load_module("validate_openspec_test_mod", SCRIPTS_DIR / "validate-openspec.py")
doc = load_module("doctor_test_mod", SCRIPTS_DIR / "doctor.py")


# The fields that every example declares before its `caps`.
IDENTITY = 'name: "basic", version: "0.1.0", toolchain: "0.0.26"'


def make_skill(root: Path, **files: str) -> Path:
    """Write a minimal skill that passes validation, then overwrite or add `files`.

    Keys use `__` for `/`; `body` is appended to SKILL.md.
    """
    skill_dir = root / "tiny-demo"
    sections = "\n\n".join(f"## {name}" for name in vs.REQUIRED_SECTIONS)
    contents = {
        "SKILL.md": (
            "---\n"
            "name: tiny-demo\n"
            "description: Demo skill for validation tests.\n"
            "license: MIT\n"
            "compatibility: Blood v0.0.26+\n"
            "allowed-tools: Read Bash\n"
            "metadata:\n"
            "  author: LfJohnVo\n"
            "  repository: https://github.com/LfJohnVo/bloodproof\n"
            '  version: "0.1.0"\n'
            '  verified-blood-version: "v0.0.26"\n'
            '  token-budget: "1800"\n'
            '  sig-anchors: "std.sys.Fs"\n'
            '  examples: "examples/basic"\n'
            "---\n"
            f"{sections}\n\nVerify with `blood map --sig std.sys`.\n{files.pop('body', '')}"
        ),
        "examples/basic/package.blood": f'Package {{ {IDENTITY}, caps: [] }}\n',
        "examples/basic/basic_tests.blood": 'test "ok" {\n    let total = 1 + 1\n    assert total == 2\n}\n',
    }
    contents.update({key.replace("__", "/"): text for key, text in files.items()})
    for rel, text in contents.items():
        path = skill_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return skill_dir


def skill_errors(sigs: dict[str, str] | None = None, **files: str) -> str:
    """Validate a `make_skill` skill and return its errors, one per line."""
    with tempfile.TemporaryDirectory() as tmp:
        errors: list[str] = []
        vs.validate_skill(make_skill(Path(tmp), **files), True, True, sigs, errors, [])
        return "\n".join(errors)


# One line of each kind found in the std.sig and pkg.sig that Blood v0.0.26 ships.
SIG_LINES = """\
# Every public definition in std/ and pkg/ (http, otel, sql, verify), one line each.
shareable service std.sys.Fs default std.sys.SystemFs
fn std.sys.Fs.read_text(path: str) -> str fails { std.sys.IoError, std.Malformed }
layer std.sys.MemFs(): std.sys.Fs, std.sys.VolumeSwap
struct std.sys.IoError { kind: std.sys.IoKind, path: str }
linear struct std.crypto.Secret<T> { .. }
fn std.num.clamp<T: std.Ord>(move x: T, move lo: T, move hi: T) -> T
impl std.Json for bool
const http.ANY_ADDR: u32 = 0
bundle http.Client.Host = { std.sys.Host, http.Client.Live }
struct http.ServeOptions { addr: u32 = LOOPBACK, drain_ms: u64 = 5000 }
extern service otel.ExitHook
enum verify.Proof<A> { Proved { stats: ProofStats }, Violated { detail: str } }
"""


def drift(taught: dict[str, list[str]], *edits: tuple[str, str]) -> dict:
    """Diff SIG_LINES against a copy with each `(old, new)` edit applied."""
    changed = SIG_LINES
    for old, new in edits:
        assert changed.count(old) == 1, old
        changed = changed.replace(old, new)
    with tempfile.TemporaryDirectory() as tmp:
        for name, text in (("prev", SIG_LINES), ("next", changed)):
            folder = Path(tmp) / name
            folder.mkdir()
            (folder / "std.sig").write_text(text, encoding="utf-8")
            (folder / "pkg.sig").write_text("", encoding="utf-8")
        return sd.compute_diff(Path(tmp) / "prev", Path(tmp) / "next", "v0.0.26", "v0.0.27", taught)


class ValidateSkillsTests(unittest.TestCase):
    def test_minimal_skill_has_no_errors(self) -> None:
        self.assertEqual(skill_errors(), "")

    def test_example_manifest_must_declare_package_caps(self) -> None:
        for manifest in (
            'Package { name: "basic" }\n',
            'Package { name: "basic", test_caps: [.Random] }\n',
            'Package {\n    // caps: []\n    name: "basic",\n}\n',
            'Package {\n    name: "basic", // caps: []\n}\n',
            'Package { name: "basic", description: "caps: []" }\n',
            'Package { name: "basic", deps: [Dep { name: "core", source: .Path { path: "../core" }, caps: [] }] }\n',
        ):
            with self.subTest(manifest=manifest):
                self.assertIn("explicit 'caps'", skill_errors(**{"examples/basic/package.blood": manifest}))
        url_first = f'Package {{ homepage: "https://example.test", {IDENTITY}, caps: [] }}\n'
        self.assertEqual(skill_errors(**{"examples/basic/package.blood": url_first}), "")

    def test_example_manifest_must_declare_its_version_and_pin_the_verified_toolchain(self) -> None:
        version, pin = 'version: "0.1.0"', 'toolchain: "0.0.26"'
        for fields, reported in (
            (pin, "declare a 'version'"),
            (f'version: "", {pin}', "declare a 'version'"),
            (f'{pin}, deps: [Dep {{ name: "core", {version} }}]', "declare a 'version'"),
            (version, 'pin `toolchain: "0.0.26"`'),
            (f'{version}, toolchain: "0.0.25"', 'pin `toolchain: "0.0.26"`'),
            (f'{version} // {pin}\n', 'pin `toolchain: "0.0.26"`'),
            (f'{version}, description: "toolchain: 0.0.26"', 'pin `toolchain: "0.0.26"`'),
        ):
            with self.subTest(fields=fields):
                manifest = f'Package {{ name: "basic", caps: [], {fields} }}\n'
                errors = skill_errors(**{"examples/basic/package.blood": manifest})
                self.assertIn(reported, errors)
                self.assertEqual(len(errors.splitlines()), 1)

    def test_fetched_dependency_requires_lockfile(self) -> None:
        manifest = f'Package {{ {IDENTITY}, caps: [], test_deps: [Dep {{ name: "verify", source: .Blood }}] }}\n'
        files = {"examples/basic/package.blood": manifest}
        self.assertIn("package.lock", skill_errors(**files))
        files["examples/basic/package.lock"] = "Lock {}\n"
        self.assertEqual(skill_errors(**files), "")

    def test_verify_block_does_not_count_as_a_test(self) -> None:
        files = {"examples/basic/basic_tests.blood": 'verify "never compiled" { assert true }\n'}
        self.assertIn("no executable 'test", skill_errors(**files))

    def test_unlisted_example_is_rejected(self) -> None:
        files = {"examples/forgotten/package.blood": 'Package { name: "forgotten", caps: [] }\n'}
        self.assertIn("not listed in metadata.examples", skill_errors(**files))

    def test_known_wrong_claims_are_rejected_in_skill_and_references(self) -> None:
        for wrong, _ in vs.KNOWN_WRONG:
            with self.subTest(wrong=wrong):
                self.assertIn(wrong, skill_errors(body=f"See `{wrong}`.\n"))
                self.assertIn(wrong, skill_errors(**{"references/notes.md": f"# Notes\n\nSee `{wrong}`.\n"}))

    def test_blood_snippet_must_be_an_excerpt_of_a_compiled_example(self) -> None:
        excerpt = "```blood\nlet total = 1 + 1\nassert total == 2\n```\n"
        self.assertEqual(skill_errors(body=excerpt), "")
        invented = "```blood\nlet total = 1 + 1\n\nassert total == 3\n```\n"
        self.assertIn("assert total == 3", skill_errors(body=invented))
        self.assertIn("assert total == 3", skill_errors(**{"references/notes.md": invented}))

    def test_blood_snippet_is_checked_whatever_fence_holds_it(self) -> None:
        for block in (
            "~~~Blood\nassert total == 3\n~~~\n",
            "````blood\nassert total == 3\n````\n",
            "``` blood\nassert total == 3\n```\n",
            "1. Step\n\n   ```blood\n   assert total == 3\n   ```\n",
            "```blood\nlet total = 1 + 1\n``` not a closing fence\nassert total == 3\n```\n",
            "```blood\nassert total == 3\n",
        ):
            with self.subTest(block=block):
                self.assertIn("assert total == 3", skill_errors(body=block))
        for hidden in ("> ```blood\n> assert total == 3\n> ```\n", "- ~~~ Blood\n  assert total == 3\n  ~~~\n", "1. > ```blood\n"):
            with self.subTest(hidden=hidden):
                self.assertIn("on a line of its own", skill_errors(body=hidden))

    def test_only_a_blood_fence_starts_a_blood_snippet(self) -> None:
        for text in ("```blood check``` compiles it.\n", "```blood-lock\nLock {}\n```\n", "- `blood test`\n", "> Run `blood`.\n"):
            with self.subTest(text=text):
                self.assertEqual(skill_errors(body=text), "")

    def test_blood_snippet_keeps_the_text_order_and_file_of_its_example(self) -> None:
        files = {
            "examples/basic/basic_tests.blood": 'test "ok" {\n    let name = "a b"\n\n    let size = 3\n    assert size == 3\n}\n',
            "examples/basic/other.blood": "pub fn other() -> u64 { 7 }\n",
        }
        for code, accepted in (
            ('let name = "a b"\n\nassert size == 3', True),
            ('let name = "a  b"', False),
            ('assert size == 3\n\nlet name = "a b"', False),
            ('let name = "a b"\n\npub fn other() -> u64 { 7 }', False),
        ):
            with self.subTest(code=code):
                self.assertEqual(skill_errors(body=f"```blood\n{code}\n```\n", **files) == "", accepted)

    def test_blood_snippet_of_repeated_lines_is_checked_quickly(self) -> None:
        line = "assert size == 3"
        files = {"examples/basic/basic_tests.blood": 'test "ok" {\n    let size = 3\n' + f"    {line}\n\n" * 40 + "}\n"}
        for last, accepted in ((line, True), ("assert size == 4", False)):
            with self.subTest(last=last):
                start = time.monotonic()
                errors = skill_errors(body="```blood\n" + f"{line}\n\n" * 8 + f"{last}\n```\n", **files)
                self.assertLess(time.monotonic() - start, 5)
                self.assertEqual(errors == "", accepted)

    def test_estimate_tokens_scales_with_length(self) -> None:
        short = vs.estimate_tokens("hello world")
        long = vs.estimate_tokens("hello world " * 100)
        self.assertGreater(short, 0)
        self.assertGreater(long, short * 50)

    def test_parse_frontmatter_reads_metadata(self) -> None:
        sample = (
            "---\n"
            "name: demo-skill\n"
            'description: "Short test description."\n'
            "license: MIT\n"
            "metadata:\n"
            "  author: LfJohnVo\n"
            '  version: "0.1.0"\n'
            "---\n"
            "# Heading\n"
        )
        fm, body = vs.parse_frontmatter(sample)
        self.assertEqual(fm["name"], "demo-skill")
        self.assertEqual(fm["metadata"]["author"], "LfJohnVo")
        self.assertEqual(fm["metadata"]["version"], "0.1.0")
        self.assertIn("# Heading", body)

    def test_parse_frontmatter_rejects_malformed_scalars(self) -> None:
        for bad_val in ('"unterminated', "[unclosed, list", "{bad: map", "trailing'"):
            sample = f"---\nname: demo\ndescription: {bad_val}\n---\n# Body\n"
            with self.assertRaises(ValueError):
                vs.parse_frontmatter(sample)

    def test_symbol_exists_reads_every_kind_of_signature_line(self) -> None:
        sigs = vs.index_signatures(SIG_LINES)
        for symbol in (
            "std.sys.Fs",  # shareable service
            "std.sys.Fs.read_text",  # service operation
            "std.sys.MemFs",  # layer with parameters
            "std.crypto.Secret",  # linear struct
            "std.num.clamp",  # generic function
            "http.ANY_ADDR",  # constant
            "http.Client.Host",  # bundle
            "otel",  # namespace, defined only through its members
            "verify.Proof.Proved",  # enum variant
        ):
            with self.subTest(symbol=symbol):
                self.assertTrue(vs.symbol_exists(symbol, sigs))

    def test_definitions_of_an_unknown_kind_are_still_indexed_by_name(self) -> None:
        sigs = vs.index_signatures("pure macro std.fmt.stamp(x: u64) -> str\nimpl std.Clone for std.Vec\n")
        self.assertEqual(list(sigs), ["std.fmt.stamp", "impl std.Clone for std.Vec"])

    def test_symbol_exists_rejects_names_that_are_only_mentioned(self) -> None:
        sigs = vs.index_signatures(SIG_LINES)
        for symbol in (
            "std.sys.F",  # prefix of a longer name
            "std.sys.SystemFs",  # appears inside another signature
            "std.sys.Fs.erase",  # unknown operation
            "sql",  # appears only in a comment
            "verify.Proof.Refuted",  # unknown variant
            "std.sys.IoError.path",  # struct field, not a symbol
        ):
            with self.subTest(symbol=symbol):
                self.assertFalse(vs.symbol_exists(symbol, sigs))

    def test_cited_symbol_needs_a_covering_anchor(self) -> None:
        self.assertIn("`std.Tape`", skill_errors(body="Draw input from `std.Tape`.\n"))
        self.assertIn("`sql.Db`", skill_errors(**{"references/notes.md": "# Notes\n\nQuery `sql.Db`.\n"}))
        for covered in ("std.sys.Fs", "std.sys.Fs.read_text", "std.sys", "std.sig", "docs/std.md", "Fs.read_text"):
            with self.subTest(covered=covered):
                self.assertEqual(skill_errors(body=f"See `{covered}`.\n"), "")
        anchors = {"std.sys.Env.Test": ["std.sys.Env"], "std.sys": []}
        for anchor, uncovered in anchors.items():
            with self.subTest(anchor=anchor):
                errors: list[str] = []
                vs.check_anchor_coverage(Path("notes.md"), "`std.sys`, `std.sys.Env`, `std.sys.Env.Test`", [anchor], errors)
                self.assertEqual([error.split("`")[1] for error in errors], uncovered)

    def test_cited_symbol_must_exist_in_the_signature_files(self) -> None:
        sigs = vs.index_signatures(SIG_LINES)
        self.assertEqual(skill_errors(sigs=sigs, body="Call `std.sys.Fs.read_text`.\n"), "")
        self.assertIn("`std.sys.Fs.erase`", skill_errors(sigs=sigs, body="Call `std.sys.Fs.erase`.\n"))

    def test_validate_skill_rejects_overweight_skill_and_missing_anchor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = Path(tmp) / "tiny-demo"
            ex_dir = skill_dir / "examples" / "basic"
            ex_dir.mkdir(parents=True)
            (ex_dir / "package.blood").write_text('Package { name: "basic", caps: [], deps: [] }\n', encoding="utf-8")
            (ex_dir / "basic_test.blood").write_text('test "ok" { assert 1 == 1 }\n', encoding="utf-8")

            huge_body = "\n".join(
                [
                    "## When to Use & Prerequisite",
                    "Verify with `blood map --sig std.sys`.",
                    "## Core Rules",
                    "## Canonical Pattern",
                    "## Agent Guardrails (Anti-Shortcuts)",
                    "## Verification Loop",
                    "## Progressive Disclosure Index",
                    "[broken](references/missing.md)",
                    "word " * 2200,
                ]
            )
            skill_md = (
                "---\n"
                "name: tiny-demo\n"
                "description: Demo skill for negative validation tests.\n"
                "license: MIT\n"
                "compatibility: Blood v0.0.26+\n"
                "allowed-tools: Read Bash\n"
                "metadata:\n"
                "  author: LfJohnVo\n"
                "  repository: https://github.com/LfJohnVo/bloodproof\n"
                '  version: "0.1.0"\n'
                '  verified-blood-version: "v0.0.26"\n'
                '  token-budget: "1800"\n'
                '  sig-anchors: "std.does.NotExist"\n'
                '  examples: "examples/basic"\n'
                "---\n"
                + huge_body
            )
            (skill_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")

            errors: list[str] = []
            warnings: list[str] = []
            vs.validate_skill(
                skill_dir,
                check_tokens=True,
                check_structure=True,
                sigs=vs.index_signatures("fn std.sys.Fs() -> ()\n"),
                errors=errors,
                warnings=warnings,
            )
            joined = "\n".join(errors)
            self.assertIn("exceeds hard limit 1800", joined)
            self.assertIn("std.does.NotExist", joined)
            self.assertIn("broken relative link", joined)


class SigDiffTests(unittest.TestCase):
    def test_every_kind_of_line_counts_as_modified_not_removed_and_added(self) -> None:
        for old, new in (
            ("std.sys.Fs default std.sys.SystemFs", "std.sys.Fs default std.sys.HostFs"),
            ("layer std.sys.MemFs(): std.sys.Fs,", "layer std.sys.MemFs(quota: u64): std.sys.Fs,"),
            ("const http.ANY_ADDR: u32 = 0", "const http.ANY_ADDR: u64 = 0"),
            ("linear struct std.crypto.Secret<T> { .. }", "linear struct std.crypto.Secret<T, N> { .. }"),
            ("bundle http.Client.Host = { std.sys.Host,", "bundle http.Client.Host = {"),
            ("extern service otel.ExitHook", "shareable extern service otel.ExitHook"),
        ):
            with self.subTest(new=new):
                counts = drift({}, (old, new))["counts"]
                self.assertEqual((counts["added"], counts["removed"], counts["modified"]), (0, 0, 1))

    def test_only_changes_to_taught_symbols_impact_a_skill(self) -> None:
        edit = ("drain_ms: u64 = 5000", "drain_ms: u64 = 9000")
        # `http` is a namespace: a change in a member the skill never cites is not its problem.
        self.assertEqual(drift({"web": ["http", "http.ANY_ADDR"]}, edit)["impacted_skills"], {})
        (hit,) = drift({"web": ["http", "http.ServeOptions"]}, edit)["impacted_skills"]["web"]
        self.assertEqual((hit["symbol"], hit["change"]), ("http.ServeOptions", "modified"))
        self.assertIn("5000", hit["before"])
        self.assertIn("9000", hit["after"])

    def test_change_to_a_member_or_to_the_owner_impacts_a_taught_symbol(self) -> None:
        member = drift({"files": ["std.sys.Fs"]}, ("read_text(path: str)", "read_text(path: str, max: u64)"))
        self.assertEqual(member["impacted_skills"]["files"][0]["symbol"], "std.sys.Fs.read_text")
        owner = drift({"proofs": ["verify.Proof.Proved"]}, ("Proved { stats: ProofStats }", "Proved"))
        self.assertEqual(owner["impacted_skills"]["proofs"][0]["symbol"], "verify.Proof")

    def test_removed_symbol_and_removed_namespace_are_reported(self) -> None:
        clamp = "fn std.num.clamp<T: std.Ord>(move x: T, move lo: T, move hi: T) -> T\n"
        (hit,) = drift({"math": ["std.num.clamp"]}, (clamp, ""))["impacted_skills"]["math"]
        self.assertEqual((hit["symbol"], hit["change"], hit["after"]), ("std.num.clamp", "removed", ""))
        self.assertEqual(hit["before"], clamp.strip())
        (gone,) = drift({"traces": ["otel"]}, ("extern service otel.ExitHook\n", ""))["impacted_skills"]["traces"]
        self.assertEqual((gone["symbol"], gone["change"], gone["after"]), ("otel", "removed", ""))
        self.assertEqual(gone["before"], "extern service otel.ExitHook")

    def test_large_removed_namespace_does_not_hide_the_symbols_a_skill_names(self) -> None:
        prev = {f"http.{name}": f"fn http.{name}() -> ()" for name in ("serve", *(f"m{number}" for number in range(500)))}
        hits = sd.skill_impact(["http", "http.serve", "json.nope"], dict.fromkeys(prev, "removed"), prev, {})
        md = sd.render_markdown({**drift({}), "impacted_skills": {"web": hits}})
        self.assertIn("- fn http.serve() -> ()\n", md)
        self.assertIn("- json.nope (missing)\n", md)

    def test_symbol_absent_from_both_releases_is_reported_as_missing(self) -> None:
        (hit,) = drift({"files": ["std.sys.Nope"]})["impacted_skills"]["files"]
        self.assertEqual((hit["symbol"], hit["change"]), ("std.sys.Nope", "missing"))

    def test_markdown_keeps_signatures_readable_and_short(self) -> None:
        long_tail = "x" * 4000
        report = drift(
            {"math": ["std.num.clamp"]},
            ("move hi: T) -> T", f"move hi: T, key: |T| -> K) -> T requires {long_tail}"),
        )
        md = sd.render_markdown(report)
        # A table cell would break at the closure's `|`.
        self.assertIn("- fn std.num.clamp<T: std.Ord>(move x: T, move lo: T, move hi: T) -> T\n", md)
        self.assertIn("+ fn std.num.clamp<T: std.Ord>(move x: T, move lo: T, move hi: T, key: |T| -> K)", md)
        self.assertNotIn(long_tail, md)
        self.assertIn(long_tail, report["impacted_skills"]["math"][0]["after"])

    def test_markdown_fits_in_an_issue_however_much_changed(self) -> None:
        hit = {"symbol": "std.x", "change": "modified", "before": "x" * 900, "after": "y" * 900}
        for skills in (1, 4, 50):
            with self.subTest(skills=skills):
                impacted = {f"skill-{number}": [hit] * 400 for number in range(skills)}
                md = sd.render_markdown({**drift({}), "impacted_skills": impacted})
                self.assertLess(len(md), 65_536 - 24_000 - 4_000)  # leaves room for the logs and the text around them
                self.assertEqual(md.count("more lines in the JSON report"), skills)

    def test_repository_skills_watch_the_symbols_their_text_cites(self) -> None:
        taught = sd.collect_taught_symbols()
        self.assertIn("std.num.parse_u64", taught["blood-migration"])
        self.assertIn("http.serve", taught["blood-backend-api"])
        self.assertIn("verify.Proof.Proved", taught["blood-verification"])

    def test_compute_diff_refuses_a_missing_signature_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "std.sig").write_text("fn std.sys.Fs() -> ()\n", encoding="utf-8")
            with self.assertRaises(FileNotFoundError):
                sd.compute_diff(Path(tmp), Path(tmp), "v0.0.26", "v0.0.27")


class CompatMatrixTests(unittest.TestCase):
    def test_build_artifacts_three_state_badge(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            isolated_compat = Path(tmp) / "compatibility.json"
            orig = ucm.COMPAT_PATH
            try:
                ucm.COMPAT_PATH = isolated_compat
                # Red when any skill fails
                fail_file = Path(tmp) / "fail.json"
                fail_file.write_text(
                    '{"skills": {"blood-migration": {"status": "fail", "examples": 2}}}',
                    encoding="utf-8",
                )
                _, badge_red, manifest, block = ucm.build_artifacts("v0.0.26", ucm.load_results(fail_file), None, touch_timestamp=False)
                self.assertEqual(badge_red["color"], "red")
                self.assertIn("Drift on v0.0.26", badge_red["message"])
                self.assertIn("⚠️ Fail", block)
                self.assertEqual(manifest["repository"], "LfJohnVo/bloodproof")

                # Green only when ALL skills report pass
                pass_file = Path(tmp) / "pass.json"
                pass_file.write_text(
                    '{"skills": {'
                    '"blood-migration": {"status": "pass"}, '
                    '"blood-effects-architecture": {"status": "pass"}, '
                    '"blood-verification": {"status": "pass"}, '
                    '"blood-backend-api": {"status": "pass"}'
                    "}}",
                    encoding="utf-8",
                )
                _, badge_green, _, _ = ucm.build_artifacts("v0.0.26", ucm.load_results(pass_file), None, touch_timestamp=False)
                self.assertEqual(badge_green["color"], "brightgreen")
                self.assertEqual(badge_green["message"], "Verified v0.0.26")

                # Blue when partial / baseline only
                partial_file = Path(tmp) / "partial.json"
                partial_file.write_text(
                    '{"skills": {"blood-migration": {"status": "pass"}}}',
                    encoding="utf-8",
                )
                _, badge_blue, _, _ = ucm.build_artifacts("v0.0.26", ucm.load_results(partial_file), None, touch_timestamp=False)
                self.assertEqual(badge_blue["color"], "blue")
                self.assertEqual(badge_blue["message"], "Baseline v0.0.26")
            finally:
                ucm.COMPAT_PATH = orig

    def test_existing_failure_persists_without_new_results(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_compat = Path(tmp) / "compatibility.json"
            fake_compat.write_text(
                '{"verified_blood_version": "v0.0.26", "skills": {"blood-migration": {"status": "fail"}}}',
                encoding="utf-8",
            )
            orig = ucm.COMPAT_PATH
            try:
                ucm.COMPAT_PATH = fake_compat
                compat, badge, _, _ = ucm.build_artifacts("v0.0.26", None, None, touch_timestamp=False)
            finally:
                ucm.COMPAT_PATH = orig
            self.assertEqual(compat["skills"]["blood-migration"]["status"], "fail")
            self.assertEqual(badge["color"], "red")

    def test_unreadable_results_stop_a_version_bump_before_it_changes_a_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for part in ("scripts", "skills", "openspec", "badges"):
                shutil.copytree(ROOT / part, root / part, ignore=shutil.ignore_patterns("__pycache__"))
            for part in ("BLOOD_VERSION", "README.md", "compatibility.json", "skills-manifest.json"):
                shutil.copy(ROOT / part, root / part)
            before = files_under(root)
            bump = [sys.executable, "-B", "scripts/update-compat-matrix.py", "--bump-blood-version", "v9.9.9"]
            for name, content in (("missing", None), ("cut", '{"skills": {'), ("empty", "{}"), ("list", '{"skills": []}')):
                with self.subTest(results=name):
                    results = root.parent / f"{root.name}-{name}.json"
                    if content is not None:
                        results.write_text(content, encoding="utf-8")
                        self.addCleanup(results.unlink)
                    proc = subprocess.run([*bump, "--results", str(results)], cwd=root, capture_output=True, text=True)
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertIn(results.name if name != "cut" else "JSONDecodeError", proc.stderr)
                    self.assertEqual(files_under(root), before)
            proc = subprocess.run(bump, cwd=root, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual((root / "BLOOD_VERSION").read_text(encoding="utf-8"), "v9.9.9\n")
            manifests = [path.read_text(encoding="utf-8") for path in root.glob("skills/*/examples/*/package.blood")]
            self.assertTrue(manifests)
            for manifest in manifests:
                self.assertEqual(re.findall(r'^ *toolchain: "(.*)"$', manifest, re.MULTILINE), ["9.9.9"], manifest)

    def test_inject_readme_matrix_requires_markers(self) -> None:
        with self.assertRaises(ValueError):
            ucm.inject_readme_matrix("# Missing markers\n", "matrix")
        updated = ucm.inject_readme_matrix(
            f"Top\n{ucm.START_MARKER}\nold\n{ucm.END_MARKER}\nBottom\n",
            f"{ucm.START_MARKER}\nnew\n{ucm.END_MARKER}",
        )
        self.assertIn("\nnew\n", updated)
        self.assertNotIn("\nold\n", updated)

    def test_sha256_dir_normalizes_crlf_line_endings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            a = Path(tmp) / "a"
            b = Path(tmp) / "b"
            a.mkdir()
            b.mkdir()
            (a / "SKILL.md").write_bytes(b"line1\nline2\n")
            (a / "ref.md").write_bytes(b"hello\n")
            (b / "SKILL.md").write_bytes(b"line1\r\nline2\r\n")
            (b / "ref.md").write_bytes(b"hello\r\n")
            self.assertEqual(ucm.sha256_dir(a), ucm.sha256_dir(b))

    def test_running_an_example_does_not_change_the_skill_hash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp)
            (skill / "SKILL.md").write_text("text\n", encoding="utf-8")
            before = ucm.sha256_dir(skill)
            example = skill / "examples" / "orders"
            (example / "target").mkdir(parents=True)
            for left_behind in ("orders.db", "orders.db-wal", "orders-api", "target/main.o"):
                (example / left_behind).write_bytes(b"")
            self.assertEqual(ucm.sha256_dir(skill), before)
            (example / "main.blood").write_bytes(b"")
            self.assertNotEqual(ucm.sha256_dir(skill), before)


class ValidateOpenSpecTests(unittest.TestCase):
    def test_check_workflows_rejects_unpinned_action_and_missing_permissions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wf_dir = root / ".github" / "workflows"
            wf_dir.mkdir(parents=True)
            (wf_dir / "bad.yml").write_text(
                "name: Bad\n"
                "on: [push]\n"
                "jobs:\n"
                "  test:\n"
                "    runs-on: ubuntu-24.04\n"
                "    steps:\n"
                "      - uses: actions/checkout@v4\n",
                encoding="utf-8",
            )
            orig_root = vo.ROOT
            try:
                vo.ROOT = root
                errors: list[str] = []
                vo.check_workflows(errors)
            finally:
                vo.ROOT = orig_root
            joined = "\n".join(errors)
            self.assertIn("permissions: {}", joined)
            self.assertIn("not pinned to a 40-char commit SHA", joined)

    def test_job_that_runs_a_downloaded_toolchain_may_not_hold_a_write_token(self) -> None:
        workflow = (
            "permissions: {}\n"
            "jobs:\n"
            "  verify:\n"
            "    permissions:\n"
            "      contents: read\n"
            "    steps:\n"
            '      - run: bash scripts/install-blood-ci.sh "$VER" "$HOME/.blood"\n'
            '      - name: "write results"\n'
            '        env: { MODE: write }\n'
            "    env:\n"
            '      MODE: "write"\n'
            "  report:\n"
            "    permissions:\n"
            "      contents: write\n"
            "    steps:\n"
            "      - run: gh pr create\n"
        )
        for readonly in ("contents: read", "contents: read # not issues: write", "# issues: write\n      contents: read"):
            with self.subTest(readonly=readonly):
                self.assertEqual(vo.toolchain_jobs_with_write(workflow.replace("contents: read", readonly)), [])
        for granted in (
            "issues: write",
            'issues: "write"',
            "issues: 'write' # labels",
            "{ issues: write, actions: read }",
            "contents: read\n# labels\n\n      issues: write",
        ):
            for jobs in ("jobs:\n", "jobs: # two jobs\n"):
                with self.subTest(granted=granted, jobs=jobs):
                    unsafe = workflow.replace("contents: read", granted).replace("jobs:\n", jobs)
                    self.assertEqual(vo.toolchain_jobs_with_write(unsafe), ["verify"])
                    for quote in ('"', "'"):
                        quoted = unsafe.replace(" permissions:", f" {quote}permissions{quote}:")
                        self.assertEqual(vo.toolchain_jobs_with_write(quoted), ["verify"])

    def test_check_openspec_validates_multiple_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "BLOOD_VERSION").write_text("v0.0.26\n", encoding="utf-8")
            (root / "openspec" / "changes" / "002-incomplete").mkdir(parents=True)
            (root / "openspec" / "project.md").write_text(
                "LfJohnVo/bloodproof https://github.com/LfJohnVo/bloodproof v0.0.26\n",
                encoding="utf-8",
            )
            orig_root = vo.ROOT
            try:
                vo.ROOT = root
                errors: list[str] = []
                vo.check_openspec(errors)
            finally:
                vo.ROOT = orig_root
            joined = "\n".join(errors)
            self.assertIn("002-incomplete", joined)
            self.assertIn("proposal.md", joined)


@unittest.skipIf(os.name == "nt", "these scripts run on Linux, in CI")
class ShellScriptTests(unittest.TestCase):
    def workspace(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return Path(tmp.name)

    def run_script(self, cwd: Path, script: str, *args: str, **stubs: str) -> tuple[int, str, list[str]]:
        """Run a repository script with `stubs` first on PATH.

        Returns the exit code, the combined output, and the lines the stubs wrote to `$CALLS`.
        """
        for name, body in stubs.items():
            stub = cwd / "bin" / name
            stub.parent.mkdir(exist_ok=True)
            stub.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
            stub.chmod(0o755)
        calls = cwd / "calls.log"
        calls.touch()
        env = {**os.environ, "PATH": f"{cwd / 'bin'}:{os.environ['PATH']}", "CALLS": str(calls)}
        env.pop("GITHUB_STEP_SUMMARY", None)
        proc = subprocess.run(
            ["bash", str(ROOT / script), *args], cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
        )
        return proc.returncode, proc.stdout, calls.read_text(encoding="utf-8").splitlines()

    def run_examples(
        self, *args: str, lock: bool, failing: tuple[str, ...] = (), examples: str = "examples/basic", reply: str = "exit 2"
    ) -> tuple[int, list[str], str]:
        """Run `examples` through a stub `blood`: exit code, commands it received, recorded status.

        `lock` gives `examples/basic` a package.lock.
        """
        root = self.workspace()
        files = {"examples/plain/package.blood": 'Package { name: "plain", caps: [] }\n'}
        if lock:
            files["examples/basic/package.lock"] = "Lock {}\n"
        skill_md = make_skill(root / "skills", **files) / "SKILL.md"
        declared = skill_md.read_text(encoding="utf-8").replace('"examples/basic"', f'"{examples}"')
        skill_md.write_text(declared, encoding="utf-8")
        (root / "scripts").mkdir()
        shutil.copy(SCRIPTS_DIR / "validate-skills.py", root / "scripts")
        fail = "".join(f'[ "$*" != "{command}" ] || {{ {reply}; }}\n' for command in failing)
        blood = f'[ "$1" = "--version" ] && exec echo "blood 0.0.26"\necho "$*" >> "$CALLS"\n{fail}exit 0'
        rc, _, calls = self.run_script(root, "scripts/run-blood-examples.sh", "--results", "out.json", *args, blood=blood)
        results = json.loads((root / "out.json").read_text(encoding="utf-8"))
        return rc, calls, results["skills"]["tiny-demo"]["status"]

    def test_example_runner_fetches_packages_only_for_locked_examples(self) -> None:
        checks = ["check", "lint", "test"]
        for lock, args, expected in (
            (False, [], checks),
            (False, ["--update-locks"], checks),
            (True, [], ["pkg fetch", *checks]),
            (True, ["--update-locks"], ["pkg update", "pkg fetch", *checks]),
        ):
            with self.subTest(lock=lock, args=args):
                self.assertEqual(self.run_examples(*args, lock=lock), (0, expected, "pass"))

    def test_example_runner_moves_the_toolchain_pin_only_with_the_locks(self) -> None:
        for args, pin in (((), "0.0.25"), (("--update-locks",), "0.0.26")):
            with self.subTest(args=args):
                root = self.workspace()
                manifest = 'Package {\n    name: "basic"\n    version: "0.0.1"\n    toolchain: "0.0.25"\n    caps: []\n}\n'
                skill = make_skill(root / "skills", **{"examples/basic/package.blood": manifest})
                (root / "scripts").mkdir()
                shutil.copy(SCRIPTS_DIR / "validate-skills.py", root / "scripts")
                blood = '[ "$1" != "--version" ] || echo "blood 0.0.26 (#de7e0ab5, store vintage #b6a0044a)"'
                rc, output, _ = self.run_script(root, "scripts/run-blood-examples.sh", *args, blood=blood)
                self.assertEqual(rc, 0, output)
                written = (skill / "examples/basic/package.blood").read_text(encoding="utf-8")
                self.assertEqual(written, manifest.replace("0.0.25", pin))

    def test_example_runner_reports_the_first_failing_step(self) -> None:
        checks = ["check", "lint", "test"]
        for number, step in enumerate(checks, start=1):
            with self.subTest(step=step):
                self.assertEqual(self.run_examples(lock=False, failing=(step,)), (1, checks[:number], "fail"))

    def test_example_runner_tells_missing_packages_from_a_failed_check(self) -> None:
        self.assertEqual(self.run_examples(lock=True, failing=("pkg fetch",)), (2, ["pkg fetch"], "fail"))
        update = self.run_examples("--update-locks", lock=True, failing=("pkg update",))
        self.assertEqual(update, (2, ["pkg update"], "fail"))
        for examples in ("examples/basic, examples/plain", "examples/plain, examples/basic"):
            with self.subTest(examples=examples):
                rc, calls, status = self.run_examples(lock=True, failing=("pkg fetch", "check"), examples=examples)
                self.assertEqual((rc, sorted(calls), status), (1, ["check", "pkg fetch"], "fail"))

    def test_example_runner_reports_a_rejected_manifest_as_a_failed_check(self) -> None:
        for reply in ("echo './package.blood: 10:9: Grant needs a field' >&2; exit 2", "exit 3"):
            with self.subTest(reply=reply):
                update = self.run_examples("--update-locks", lock=True, failing=("pkg update",), reply=reply)
                self.assertEqual(update, (1, ["pkg update"], "fail"))

    def install(self, published: tuple[str, ...], tampered: bool = False) -> tuple[int, str, list[str]]:
        """Install a made-up release that a stub `curl` serves; its `blood` logs every execution."""
        root = self.workspace()
        release = root / "release"
        content = release / "content"
        (content / "std-store").mkdir(parents=True)
        (content / "share" / "skill").mkdir(parents=True)
        for name in ("std.sig", "pkg.sig"):
            if name in published:
                (content / "share" / "skill" / name).write_text(SIG_LINES, encoding="utf-8")
        blood = content / "blood"
        blood.write_text('#!/bin/sh\necho ran >> "$CALLS"\n', encoding="utf-8")
        blood.chmod(0o755)
        archive = release / "blood-linux-x86_64.tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(content, arcname="blood-v0.0.26")
        digest = hashlib.sha256(b"other" if tampered else archive.read_bytes()).hexdigest()
        (release / "SHA256SUMS.txt").write_text(f"{digest}  {archive.name}\n", encoding="utf-8")
        assets = [
            {"name": name, "browser_download_url": f"https://example.test/{name}"}
            for name in (archive.name, "SHA256SUMS.txt")
            if name in (archive.name, *published)
        ]
        (release / "v0.0.26").write_text(json.dumps({"assets": assets}), encoding="utf-8")
        curl = f'while [ "$1" != "-o" ]; do url="$1"; shift; done\ncp "{release}/$(basename "$url")" "$2"'
        return self.run_script(
            root,
            "scripts/install-blood-ci.sh",
            "v0.0.26",
            str(root / "installed"),
            curl=curl,
            clang='echo "clang version 18.1.3"',
        )

    def test_installer_never_runs_an_unverified_toolchain(self) -> None:
        self.assertEqual(self.install(("SHA256SUMS.txt", "std.sig", "pkg.sig"))[::2], (0, ["ran"]))
        rc, output, runs = self.install(("std.sig", "pkg.sig"))
        self.assertEqual((rc, runs), (1, []), output)
        self.assertIn("refusing to run an unverified toolchain", output)
        rc, output, runs = self.install(("SHA256SUMS.txt", "std.sig", "pkg.sig"), tampered=True)
        self.assertEqual((rc, runs), (1, []), output)

    def test_installer_rejects_a_release_without_both_signature_files(self) -> None:
        rc, output, _ = self.install(("SHA256SUMS.txt", "std.sig"))
        self.assertEqual(rc, 1, output)
        self.assertIn("does not ship share/skill/pkg.sig", output)

    def test_compare_sigs_reports_changed_lines_but_not_moved_ones(self) -> None:
        root = self.workspace()
        moved = "\n".join(reversed(SIG_LINES.splitlines())) + "\n"
        for folder, text in (("prev", SIG_LINES), ("next", moved.replace("ANY_ADDR: u32", "ANY_ADDR: u64"))):
            (root / folder).mkdir()
            for name in vs.SIG_FILES:
                (root / folder / name).write_text(text if name == "pkg.sig" else SIG_LINES, encoding="utf-8")
        script = "skills/blood-migration/scripts/compare-sigs.sh"
        rc, output, _ = self.run_script(root, script, "prev", "next")
        changed = [line for line in output.splitlines() if line[:1] in "+-" and line[:3] not in ("+++", "---")]
        self.assertEqual((rc, changed), (0, ["-const http.ANY_ADDR: u32 = 0", "+const http.ANY_ADDR: u64 = 0"]))
        self.assertEqual(self.run_script(root, script, "prev", "next", sort="exit 2")[0], 2)
        (root / "bin" / "sort").unlink()
        self.assertEqual(self.run_script(root, script, "prev", "next", diff="exit 2")[0], 2)
        (root / "bin" / "diff").unlink()
        (root / "prev").rename(root / "previous release")
        same = self.run_script(root, script, "previous release", "previous release")
        self.assertEqual(same[:2], (0, "=== Diff: std.sig ===\n=== Diff: pkg.sig ===\n"))
        self.assertEqual(self.run_script(root, script, "previous release")[0], 2)
        (root / "next" / "std.sig").unlink()
        self.assertEqual(self.run_script(root, script, "previous release", "next")[0], 1)

    def run_drift_step(
        self, name: str, gh: str = "", git: str = "", scripts: dict[str, str] | None = None, **env: str
    ) -> tuple[int, str, list[str], Path]:
        """Run the drift workflow step whose name starts with `name`, on stubs of `gh` and `git`.

        `scripts` stand in for the repository scripts that the step runs.
        Returns its exit code, its output, the commands it sent to the stubs, and its folder.
        """
        steps = dict(re.findall(r"- name: (\w+).*\n(?: {8}.*\n)*? {8}run: \|\n((?: {10}.*\n|\n)+)", DRIFT_WATCH))
        root = self.workspace()
        (root / "BLOOD_VERSION").write_text("v0.0.26\n", encoding="utf-8")
        (root / "scripts").mkdir()
        for script, body in (scripts or {}).items():
            (root / "scripts" / script).write_text(body, encoding="utf-8")
        env = {"GITHUB_OUTPUT": "outputs", "GITHUB_STEP_SUMMARY": "summary", **env}
        exports = "".join(f"export {key}={shlex.quote(value)}\n" for key, value in env.items())
        (root / "step.sh").write_text(f"set -e\n{exports}{steps[name]}", encoding="utf-8")
        record = 'echo "$(basename "$0") $*" >> "$CALLS"\n'
        return *self.run_script(root, str(root / "step.sh"), gh=record + gh, git=record + git), root

    def drift_failure(
        self, status: str, issue: str = "", branch: str = "", title: str = ""
    ) -> tuple[list[str], str]:
        """Run the drift workflow's red path without any file from `verify`.

        `issue` is the open issue of an earlier run, `title` its title, and `branch` one that an earlier run pushed.
        Returns the commands it sends to `gh` and `git`, and the text of the issue.
        """
        rc, output, calls, root = self.run_drift_step(
            "Red",
            gh=f'case "$1 $2 $*" in "issue list "*title*) echo "{title}" ;; "issue list "*) echo "{issue}" ;; esac',
            git=f"""case "$1 $2" in
                "ls-remote --heads") case "refs/heads/{branch}" in $4) echo "{branch}" ;; esac ;;
                "ls-remote --exit-code" | "diff --cached") exit 1 ;;
            esac""",
            **{"DRIFT_DIR": "drift", "OWN_ISSUE": ".", "OWN_TITLE": ".", "OWN_PR": ".", "REPO_SLUG": "o/r", "RUN_URL": "run"},
            **{"PREV_VER": "v0.0.26", "NEXT_VER": "v0.0.27", "STATUS": status},
        )
        self.assertEqual(rc, 0, output)
        body = root / "issue-body.md"
        return calls, body.read_text(encoding="utf-8") if body.is_file() else ""

    def test_drift_watch_needs_a_failed_check_to_call_a_release_broken(self) -> None:
        for anchors, examples, status in ((0, 0, "pass"), (1, 0, "fail"), (0, 1, "fail"), (1, 2, "fail"), (0, 2, "")):
            with self.subTest(anchors=anchors, examples=examples):
                scripts = {"validate-skills.py": f"raise SystemExit({anchors})", "run-blood-examples.sh": f"exit {examples}"}
                rc, output, _, root = self.run_drift_step("Validate", scripts=scripts, RUNNER_TEMP="tmp")
                self.assertEqual(rc == 0, status == "pass", output)
                outputs = root / "outputs"
                written = outputs.read_text(encoding="utf-8") if outputs.is_file() else ""
                self.assertEqual(written, f"status={status}\n" if status else "")

    def test_unfinished_drift_run_is_reported_without_calling_the_release_broken(self) -> None:
        title = "--title [blood-drift] Could not verify Blood v0.0.27"
        calls, issue = self.drift_failure(status="", branch="chore/blood-drift-v0.0.25")
        self.assertEqual(calls[-1], f"gh issue create --repo o/r {title} --label blood-drift --body-file issue-body.md")
        self.assertIn("<summary>Setup Log</summary>", issue)
        self.assertNotIn("Agent Prompt", issue)
        calls, _ = self.drift_failure(status="", issue="7")
        edit = f"gh issue edit 7 --repo o/r {title} --remove-label breaking-change --body-file issue-body.md"
        self.assertEqual(calls[-1], edit)

    def test_unfinished_drift_run_keeps_the_result_of_an_earlier_one(self) -> None:
        for branch in ("chore/blood-drift-v0.0.27", "chore/blood-compat-v0.0.27"):
            with self.subTest(branch=branch):
                calls, issue = self.drift_failure(status="", issue="7", branch=branch)
                self.assertEqual([call for call in calls if call.startswith("gh ") and "issue list" not in call], [])
                self.assertEqual(issue, "")

    def test_unfinished_drift_run_keeps_a_reported_break_whose_branch_was_never_pushed(self) -> None:
        reported = "[blood-drift] Breaking drift detected on Blood"
        calls, issue = self.drift_failure(status="", issue="7", title=f"{reported} v0.0.27")
        self.assertEqual([call for call in calls if call.startswith("gh ") and "issue list" not in call], [])
        self.assertEqual(issue, "")
        for title in (f"{reported} v0.0.2", f"{reported} v0.0.25", "[blood-drift] Could not verify Blood v0.0.27"):
            with self.subTest(title=title):
                calls, _ = self.drift_failure(status="", issue="7", title=title)
                self.assertIn("gh issue edit 7", calls[-1])

    def test_breaking_drift_updates_its_issue_and_opens_a_draft_pull_request(self) -> None:
        title = "--title [blood-drift] Breaking drift detected on Blood v0.0.27"
        calls, issue = self.drift_failure(status="fail", issue="7")
        self.assertIn(f"gh issue edit 7 --repo o/r {title} --add-label breaking-change --body-file issue-body.md", calls)
        self.assertRegex(calls[-1], f"gh pr create .*--draft .*{re.escape(title)}")
        self.assertIn("Agent Prompt", issue)
        calls, _ = self.drift_failure(status="fail")
        create = f"gh issue create --repo o/r {title} --label blood-drift,breaking-change --body-file issue-body.md"
        self.assertIn(create, calls)

    def test_drift_watch_stops_at_a_version_that_was_never_released(self) -> None:
        releases = "repos/anomalyco/blood/releases"
        gh = f'case "$2" in {releases}/latest) echo v0.0.28 ;; {releases}/tags/v0.0.27) echo v0.0.27 ;; *) exit 1 ;; esac'
        for target, found in (("", "v0.0.28"), ("v0.0.27", "v0.0.27"), ("v0.0.72", "")):
            with self.subTest(target=target):
                rc, output, _, root = self.run_drift_step("Query", gh, INPUT_TARGET=target, INPUT_FORCE="false", EVENT="workflow_dispatch")
                self.assertEqual(rc == 0, bool(found), output)
                outputs = root / "outputs"
                expected = f"current_version=v0.0.26\nlatest_version={found}\nshould_run=true\n" if found else ""
                self.assertEqual(outputs.read_text(encoding="utf-8") if outputs.is_file() else "", expected)

    def test_scheduled_drift_watch_skips_a_release_it_already_reported(self) -> None:
        for event, branch, should_run in (
            ("schedule", "chore/blood-compat-v0.0.27", "false"),
            ("schedule", "chore/blood-drift-v0.0.27", "false"),
            ("schedule", "chore/blood-drift-v0.0.270", "true"),
            ("schedule", "", "true"),
            ("workflow_dispatch", "chore/blood-drift-v0.0.27", "true"),
        ):
            with self.subTest(event=event, branch=branch):
                refs = f"echo refs/heads/{branch}" if branch else ":"
                gh = f'case "$2" in repos/o/r/git/matching-refs/*) {refs} ;; *) echo v0.0.27 ;; esac'
                env = {"INPUT_TARGET": "", "INPUT_FORCE": "false", "EVENT": event, "REPO_SLUG": "o/r"}
                rc, output, _, root = self.run_drift_step("Query", gh, **env)
                self.assertEqual(rc, 0, output)
                self.assertIn(f"should_run={should_run}\n", (root / "outputs").read_text(encoding="utf-8"))

    @unittest.skipUnless(shutil.which("jq"), "needs jq")
    def test_drift_watch_leaves_the_issues_and_pull_requests_of_others_alone(self) -> None:
        filters = dict(re.findall(r"^ {6}(OWN_\w+): '(.*)'$", DRIFT_WATCH, re.MULTILINE))
        logins = ("maria", "app/", "app/dependabot", "app/github-actions")  # `gh` writes a deleted account as `app/`
        found = {
            "OWN_ISSUE": [{"number": number, "author": {"login": login}} for number, login in enumerate(logins)],
            "OWN_TITLE": [{"title": str(number), "author": {"login": login}} for number, login in enumerate(logins)],
            "OWN_PR": [{"number": number, "isCrossRepository": fork} for number, fork in enumerate((True, False))],
        }
        self.assertEqual(set(filters), set(found))
        for name, items in found.items():
            for listed, own in ((items, str(len(items) - 1)), (items[:-1], "")):
                with self.subTest(name=name, own=own):
                    jq = subprocess.run(["jq", "-r", filters[name]], input=json.dumps(listed), capture_output=True, text=True)
                    self.assertEqual((jq.returncode, jq.stdout.strip()), (0, own), jq.stderr)


def files_under(folder: Path) -> dict[str, bytes]:
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


class DriftPullRequestTests(unittest.TestCase):
    def test_compatibility_pull_request_includes_every_file_that_a_bump_writes(self) -> None:
        added = re.search(r"git add (BLOOD_VERSION .*)", DRIFT_WATCH)[1].split()
        for part in ("skills/*/SKILL.md", "skills/*/examples/*/package.blood", "skills/*/examples/*/package.lock"):
            self.assertIn(part, added)


class ReleaseTests(unittest.TestCase):
    def test_documented_version_matches_the_last_release(self) -> None:
        released = json.loads((ROOT / ".release-please-manifest.json").read_text(encoding="utf-8"))["."]
        pinned = README.split("<!-- x-release-please-start-version -->")[1].split("<!-- x-release-please-end -->")[0]
        # Release Please updates only the first version in a line, so a line can't hold two.
        versions = {tuple(re.findall(r"\d+\.\d+\.\d+", line)) for line in pinned.splitlines()}
        self.assertEqual(versions, {(), (released,)})
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn(f"\nversion: {released} # x-release-please-version\n", citation)

    def test_only_a_new_skill_can_raise_the_minor_version(self) -> None:
        config = json.loads((ROOT / "release-please-config.json").read_text(encoding="utf-8"))["packages"]["."]
        self.assertEqual(config["versioning"], "always-bump-patch")
        # Release Please proposes a release as soon as one commit has a visible type.
        visible = {section["type"] for section in config["changelog-sections"] if not section.get("hidden")}
        self.assertEqual(visible, {"feat", "fix"})


class SkillsShPageTests(unittest.TestCase):
    def test_every_skill_is_in_exactly_one_group(self) -> None:
        page = json.loads((ROOT / "skills.sh.json").read_text(encoding="utf-8"))
        grouped = [skill for group in page["groupings"] for skill in group["skills"]]
        published = [path.parent.name for path in (ROOT / "skills").glob("*/SKILL.md")]
        self.assertEqual(sorted(grouped), sorted(published))


class InstallerTests(unittest.TestCase):
    """Both installers leave an exact copy of every skill in the folders the README lists, and nothing else."""

    def setUp(self) -> None:
        self.folders = dict(re.findall(r"^\| `(\w+)` \| `(\S+)/<skill-name>/` \|$", README, re.MULTILINE))
        self.assertEqual(set(self.folders), {"antigravity", "claude", "codex", "cursor", "opencode"})
        tmp = tempfile.TemporaryDirectory(prefix="bloodproof with spaces ")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def project(self, name: str) -> Path:
        folder = self.tmp / name
        folder.mkdir()
        return folder

    def check(self, project: Path, client: str = "all", skill: str = "") -> None:
        folders = set(self.folders.values()) if client == "all" else {self.folders[client]}
        skills = {name: data for name, data in files_under(ROOT / "skills").items() if name.startswith(skill)}
        self.assertEqual(files_under(project), {f"{to}/{name}": data for to in folders for name, data in skills.items()})

    def check_local_installs(self, dash: str, *installer: str) -> None:
        def install(target: Path, **options: str) -> None:
            args = [part for name, value in options.items() for part in (f"{dash}{name}", value)]
            subprocess.run([*installer, f"{dash}local", f"{dash}target", str(target), *args], check=True, stdout=subprocess.DEVNULL)

        for client in self.folders:
            with self.subTest(client=client):
                project = self.project(client)
                install(project, client=client, skill="blood-migration")
                self.check(project, client, "blood-migration/")
        project = self.project("all")
        install(project)
        (project / self.folders["claude"] / "blood-migration" / "left-over.md").touch()
        install(project, skill="blood-migration")
        self.check(project)

    @unittest.skipIf(os.name == "nt", "install.sh runs on Linux, in CI")
    def test_shell_installer_fills_the_folder_each_client_reads(self) -> None:
        self.check_local_installs("--", "bash", str(SCRIPTS_DIR / "install.sh"))

    @unittest.skipUnless(POWERSHELL, "needs PowerShell")
    def test_powershell_installer_fills_the_folder_each_client_reads(self) -> None:
        options = ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
        self.check_local_installs("-", POWERSHELL, *options, str(SCRIPTS_DIR / "install.ps1"))

    @unittest.skipIf(os.name == "nt", "install.sh runs on Linux, in CI")
    def test_readme_shell_commands_install_every_skill(self) -> None:
        archive = self.tmp / "skills.tar.gz"
        with tarfile.open(archive, "w:gz") as bundle:
            bundle.add(ROOT / "skills", arcname="bloodproof-main/skills")
        curl = self.tmp / "bin" / "curl"
        curl.parent.mkdir()
        curl.write_text('#!/bin/sh\ncase "$2" in *.sh) cat "$TEST_INSTALLER" ;; *.tar.gz) cp "$TEST_ARCHIVE" "$4" ;; *) exit 22 ;; esac\n')
        curl.chmod(0o755)
        env = {**os.environ, "PATH": f"{curl.parent}:{os.environ['PATH']}", "TEST_ARCHIVE": str(archive)}
        env["TEST_INSTALLER"] = str(SCRIPTS_DIR / "install.sh")
        commands = re.findall(r"^curl (?=.*/bloodproof/)(?:.*\|\n)?.*$", README, re.MULTILINE)
        self.assertEqual(len(commands), 2)
        for number, command in enumerate(commands):
            with self.subTest(command=command):
                project = self.project(f"project {number}")
                subprocess.run(["bash", "-c", command], check=True, stdout=subprocess.DEVNULL, cwd=project, env=env)
                self.check(project)

    @unittest.skipUnless(POWERSHELL, "needs PowerShell")
    def test_readme_powershell_commands_install_every_skill_under_the_default_policy(self) -> None:
        archive = self.tmp / "skills.zip"
        with zipfile.ZipFile(archive, "w") as bundle:
            for name, data in files_under(ROOT / "skills").items():
                bundle.writestr(f"bloodproof-main/skills/{name}", data)
        blocks = [block for block in re.findall(r"^```powershell\n(.*?)^```$", README, re.MULTILINE | re.DOTALL) if "install.ps1" in block]
        released = json.loads((ROOT / ".release-please-manifest.json").read_text(encoding="utf-8"))["."]
        for block, script_ref, archive_ref in zip(blocks, ("main", f"v{released}"), ("heads/main", f"tags/v{released}"), strict=True):
            with self.subTest(command=block):
                project = self.project(archive_ref.replace("/", " "))
                urls = self.run_readme_powershell(block, project, archive)
                self.check(project)
                self.assertEqual(urls, [
                    f"https://raw.githubusercontent.com/LfJohnVo/bloodproof/{script_ref}/scripts/install.ps1",
                    f"https://github.com/LfJohnVo/bloodproof/archive/refs/{archive_ref}.zip",
                ])

    def run_readme_powershell(self, command: str, project: Path, archive: Path) -> list[str]:
        """Run `command` in `project` without the network, and return the URLs it asked for."""
        urls = self.tmp / f"{project.name}.urls"
        script = f"""
            function Invoke-RestMethod($Uri) {{
                Add-Content -LiteralPath $env:TEST_URLS $Uri
                Get-Content -Raw -LiteralPath $env:TEST_INSTALLER
            }}
            function Invoke-WebRequest($Uri, $OutFile, [switch]$UseBasicParsing) {{
                Add-Content -LiteralPath $env:TEST_URLS $Uri
                Copy-Item $env:TEST_ARCHIVE $OutFile
            }}
            # An antivirus that is still scanning the copied files blocks the first renames.
            function Rename-Item {{
                if (++$global:Renames -lt 3) {{ throw 'Access denied' }}
                Microsoft.PowerShell.Management\\Rename-Item @args
            }}
            {command}
        """
        env = {**os.environ, "TEST_ARCHIVE": str(archive), "TEST_INSTALLER": str(SCRIPTS_DIR / "install.ps1"), "TEST_URLS": str(urls)}
        # Restricted is the default on Windows desktops: it refuses to run script files.
        options = ["-NoProfile", "-ExecutionPolicy", "Restricted", "-Command", script]
        subprocess.run([POWERSHELL, *options], check=True, stdout=subprocess.DEVNULL, cwd=project, env=env)
        return urls.read_text(encoding="utf-8-sig").split()


class DriftIntegrationTests(unittest.TestCase):
    def test_sig_diff_feeds_compat_matrix_red_badge(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prev_dir = Path(tmp) / "prev"
            next_dir = Path(tmp) / "next"
            prev_dir.mkdir()
            next_dir.mkdir()
            (prev_dir / "std.sig").write_text("fn std.sys.Fs() -> ()\n", encoding="utf-8")
            (prev_dir / "pkg.sig").write_text("trait verify.Model<S, A>\n", encoding="utf-8")
            (next_dir / "std.sig").write_text("fn std.sys.Fs() -> ()\n", encoding="utf-8")
            (next_dir / "pkg.sig").write_text("", encoding="utf-8")

            report = sd.compute_diff(prev_dir, next_dir, "v0.0.26", "v0.0.27")
            self.assertIn("blood-verification", report["impacted_skills"])

            results_path = Path(tmp) / "results.json"
            results_path.write_text(
                '{"std_sig_sha256": "abc123", "pkg_sig_sha256": "def456", '
                '"skills": {"blood-verification": {"status": "fail", "examples": 2}}}',
                encoding="utf-8",
            )
            compat, badge, _, _ = ucm.build_artifacts("v0.0.27", ucm.load_results(results_path), None, touch_timestamp=False)
            self.assertEqual(compat["std_sig_sha256"], "abc123")
            self.assertEqual(compat["pkg_sig_sha256"], "def456")
            self.assertEqual(badge["color"], "red")
            self.assertEqual(compat["skills"]["blood-verification"]["status"], "fail")

    def test_doctor_checks_point_to_existing_scripts(self) -> None:
        self.assertGreaterEqual(len(doc.CHECKS), 5)
        for _, cmd in doc.CHECKS:
            if cmd[1].startswith("scripts/"):
                self.assertTrue((ROOT / cmd[1]).is_file(), f"Missing script referenced by doctor.py: {cmd[1]}")


if __name__ == "__main__":
    unittest.main()
