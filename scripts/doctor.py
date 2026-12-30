#!/usr/bin/env python3
"""Run all local governance, skill, drift, manifest, and unit checks for LfJohnVo/bloodproof."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CHECKS: list[tuple[str, list[str]]] = [
    ("OpenSpec & workflow audit", [sys.executable, "scripts/validate-openspec.py"]),
    (
        "Skills schema, tokens & structure",
        [sys.executable, "scripts/validate-skills.py", "--check-tokens", "--check-structure"],
    ),
    ("Signature drift self-test", [sys.executable, "scripts/sig-diff.py", "--self-test"]),
    ("Manifest & README matrix sync", [sys.executable, "scripts/update-compat-matrix.py", "--check"]),
    ("Tooling unit & integration tests", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"]),
]


def main() -> int:
    results: list[tuple[str, bool, float]] = []
    overall_ok = True

    for label, cmd in CHECKS:
        start = time.monotonic()
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        elapsed = time.monotonic() - start
        ok = proc.returncode == 0
        results.append((label, ok, elapsed))
        if not ok:
            overall_ok = False
            print(f"\n[FAIL] {label} ({elapsed:.2f}s)")
            if proc.stdout.strip():
                print(proc.stdout.strip())
            if proc.stderr.strip():
                print(proc.stderr.strip())

    print("\nLfJohnVo/bloodproof Doctor Summary")
    print("=" * 56)
    for label, ok, elapsed in results:
        tag = "PASS" if ok else "FAIL"
        print(f"  [{tag}] {label:<38} {elapsed:5.2f}s")
    print("=" * 56)

    return 0 if overall_ok else 1


if __name__ == "__main__":
    sys.exit(main())
