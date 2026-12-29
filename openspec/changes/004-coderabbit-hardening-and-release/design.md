# Design: `004-coderabbit-hardening-and-release`

## Decisions

1. **Atomic version bumps in drift PRs:** `scripts/update-compat-matrix.py --bump-blood-version <tag>` updates `BLOOD_VERSION`, `openspec/project.md`, and `skills/*/SKILL.md` (`verified-blood-version`) together before regenerating `compatibility.json`, `badges/blood-compat.json`, `skills-manifest.json`, and `README.md`.
2. **Three-state badge semantics:** `red` (`Drift on <ver>`) if any skill fails; `brightgreen` (`Verified <ver>`) only when **all** skills report `pass`; `blue` (`Baseline <ver>`) when unverified or partial.
3. **Failure-safe skill installers:** Both `scripts/install.sh` and `scripts/install.ps1` copy into a sibling temporary directory first, swap via a backup directory rename, and restore the backup if replacement fails.
4. **Full JSON validation before zero-copy cursor reads:** `json-cursor-router` validates the complete payload via `std.json.format_pretty(body)?` prior to `Cursor.field` extraction so malformed trailing members return `400 Bad Request`.
5. **Release Please baseline `0.0.0`:** Ensures the squash-merged `feat:` PR #1 triggers inaugural release PR `0.1.0` (`bump-minor-pre-major: true`).
