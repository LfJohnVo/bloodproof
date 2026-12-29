# Tasks: `004-coderabbit-hardening-and-release`

- [x] `T01` Harden `blood-drift-watch.yml` (`BLOOD_SIG_DIR`, `--prev-blood-bin`/`--next-blood-bin`, atomic version bump staging, `Closes #` drift issue link, preserve repair commits on drift branch).
- [x] `T02` Update `scripts/sig-diff.py` to separate baseline and candidate binaries and fail if baseline signatures are empty.
- [x] `T03` Update `scripts/update-compat-matrix.py` with `--bump-blood-version`, `"fail"` status persistence, and 3-state badge logic.
- [x] `T04` Harden `scripts/validate-skills.py` YAML scalar validation (unbalanced quotes, unclosed flow sequences/mappings).
- [x] `T05` Update `scripts/run-blood-examples.sh` to discover declared `metadata.examples` entries and fail on empty/missing packages.
- [x] `T06` Harden `scripts/install.sh` (piped `BASH_SOURCE[0]` guard) and atomic sibling swap in both `install.sh` and `install.ps1`.
- [x] `T07` Harden `README.md` PowerShell one-liner, clarify `CONTRIBUTING.md` `doctor.py` vs `run-blood-examples.sh`, fix `compare-sigs.sh` exit handling and `sig-diff-playbook.md` fallback docs.
- [x] `T08` Validate full JSON in `json-cursor-router` before `Cursor.field`, complete per-symbol `sig-anchors` across all 4 skills, and align `blood-backend-api/references/*.md`.
- [x] `T09` Set `.release-please-manifest.json` to `0.0.0`, add `persist-credentials: false` to `release.yml`, and expand `tests/test_tooling.py`.
