"""Pure stdlib unit tests for LfJohnVo/type-o validation, drift diffing, and matrix tooling."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tarfile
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
            "  repository: https://github.com/LfJohnVo/type-o\n"
            '  version: "0.1.0"\n'
            '  verified-blood-version: "v0.0.26"\n'
            '  token-budget: "1800"\n'
            '  sig-anchors: "std.sys.Fs"\n'
            '  examples: "examples/basic"\n'
            "---\n"
            f"{sections}\n\nVerify with `blood map --sig std.sys`.\n{files.pop('body', '')}"
        ),
        "examples/basic/package.blood": 'Package { name: "basic", caps: [] }\n',
        "examples/basic/basic_tests.blood": 'test "ok" {\n    let total = 1 + 1\n    assert total == 2\n}\n',
    }
    contents.update({key.replace("__", "/"): text for key, text in files.items()})
    for rel, text in contents.items():
        path = skill_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return skill_dir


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

    def run_examples(self, *args: str, lock: bool, failing: str = "") -> tuple[int, list[str], str]:
        """Run one example through a stub `blood`: exit code, commands it received, recorded status."""
        root = self.workspace()
        make_skill(root / "skills", **({"examples/basic/package.lock": "Lock {}\n"} if lock else {}))
        (root / "scripts").mkdir()
        shutil.copy(SCRIPTS_DIR / "validate-skills.py", root / "scripts")
        blood = f'[ "$1" = "--version" ] && exec echo "blood 0.0.26"\necho "$*" >> "$CALLS"\n[ "$*" != "{failing}" ]'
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

    def test_example_runner_reports_the_first_failing_step(self) -> None:
        self.assertEqual(self.run_examples(lock=True, failing="pkg fetch"), (1, ["pkg fetch"], "fail"))
        self.assertEqual(self.run_examples(lock=False, failing="lint"), (1, ["check", "lint"], "fail"))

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
