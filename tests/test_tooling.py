"""Pure stdlib unit tests for LfJohnVo/type-o validation, drift diffing, and matrix tooling."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"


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


class ValidateSkillsTests(unittest.TestCase):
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

    def test_anchor_exists_detects_missing_symbol(self) -> None:
        corpus = "pub fn std.sys.Fs.read_text() -> str\npub mod otel.http\n"
        self.assertTrue(vs.anchor_exists("std.sys.Fs", corpus))
        self.assertTrue(vs.anchor_exists("otel.http", corpus))
        self.assertFalse(vs.anchor_exists("std.nonexistent.Magic", corpus))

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
                "  repository: https://github.com/LfJohnVo/type-o\n"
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
                sig_corpus="pub fn std.sys.Fs() -> ()\n",
                errors=errors,
                warnings=warnings,
            )
            joined = "\n".join(errors)
            self.assertIn("exceeds hard limit 1800", joined)
            self.assertIn("std.does.NotExist", joined)
            self.assertIn("broken relative link", joined)


class SigDiffTests(unittest.TestCase):
    def test_compute_diff_classifies_added_removed_modified(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prev_dir = Path(tmp) / "prev"
            next_dir = Path(tmp) / "next"
            prev_dir.mkdir()
            next_dir.mkdir()

            (prev_dir / "std.sig").write_text(
                "pub fn std.sys.Fs.read_text(path: str) -> str\n"
                "pub fn std.num.parse_u64(s: str) -> u64\n",
                encoding="utf-8",
            )
            (prev_dir / "pkg.sig").write_text("pub mod otel\n", encoding="utf-8")

            (next_dir / "std.sig").write_text(
                "pub fn std.sys.Fs.read_text(path: str) -> str\n"
                "pub fn std.num.parse_u64(s: str, radix: u8) -> u64\n"
                "pub fn std.crypto.hash(bytes: [u8]) -> [u8]\n",
                encoding="utf-8",
            )
            (next_dir / "pkg.sig").write_text("", encoding="utf-8")

            report = sd.compute_diff(prev_dir, next_dir, "v0.0.26", "v0.0.27")
            self.assertEqual(report["counts"]["added"], 1)
            self.assertEqual(report["counts"]["removed"], 1)
            self.assertEqual(report["counts"]["modified"], 1)
            self.assertIn("blood-backend-api", report["impacted_skills"])
            self.assertIn("blood-migration", report["impacted_skills"])
            md = sd.render_markdown(report)
            self.assertIn("Signature Drift Summary", md)
            self.assertIn("otel", md)

    def test_compute_diff_refuses_empty_baseline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prev_dir = Path(tmp) / "prev"
            next_dir = Path(tmp) / "next"
            prev_dir.mkdir()
            next_dir.mkdir()
            (next_dir / "std.sig").write_text("pub fn std.sys.Fs() -> ()\n", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                sd.compute_diff(prev_dir, next_dir, "v0.0.26", "v0.0.27")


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
                _, badge_red, manifest, block = ucm.build_artifacts("v0.0.26", fail_file, None, touch_timestamp=False)
                self.assertEqual(badge_red["color"], "red")
                self.assertIn("Drift on v0.0.26", badge_red["message"])
                self.assertIn("⚠️ Fail", block)
                self.assertEqual(manifest["repository"], "LfJohnVo/type-o")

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
                _, badge_green, _, _ = ucm.build_artifacts("v0.0.26", pass_file, None, touch_timestamp=False)
                self.assertEqual(badge_green["color"], "brightgreen")
                self.assertEqual(badge_green["message"], "Verified v0.0.26")

                # Blue when partial / baseline only
                partial_file = Path(tmp) / "partial.json"
                partial_file.write_text(
                    '{"skills": {"blood-migration": {"status": "pass"}}}',
                    encoding="utf-8",
                )
                _, badge_blue, _, _ = ucm.build_artifacts("v0.0.26", partial_file, None, touch_timestamp=False)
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

    def test_check_openspec_validates_multiple_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "BLOOD_VERSION").write_text("v0.0.26\n", encoding="utf-8")
            (root / "openspec" / "changes" / "002-incomplete").mkdir(parents=True)
            (root / "openspec" / "project.md").write_text(
                "LfJohnVo/type-o https://github.com/LfJohnVo/type-o v0.0.26\n",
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


class DriftIntegrationTests(unittest.TestCase):
    def test_sig_diff_feeds_compat_matrix_red_badge(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prev_dir = Path(tmp) / "prev"
            next_dir = Path(tmp) / "next"
            prev_dir.mkdir()
            next_dir.mkdir()
            (prev_dir / "std.sig").write_text("pub fn std.sys.Fs() -> ()\n", encoding="utf-8")
            (prev_dir / "pkg.sig").write_text("pub mod verify\n", encoding="utf-8")
            (next_dir / "std.sig").write_text("pub fn std.sys.Fs() -> ()\n", encoding="utf-8")
            (next_dir / "pkg.sig").write_text("", encoding="utf-8")

            report = sd.compute_diff(prev_dir, next_dir, "v0.0.26", "v0.0.27")
            self.assertIn("blood-verification", report["impacted_skills"])

            results_path = Path(tmp) / "results.json"
            results_path.write_text(
                '{"std_sig_sha256": "abc123", "pkg_sig_sha256": "def456", '
                '"skills": {"blood-verification": {"status": "fail", "examples": 2}}}',
                encoding="utf-8",
            )
            compat, badge, _, _ = ucm.build_artifacts("v0.0.27", results_path, None, touch_timestamp=False)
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
