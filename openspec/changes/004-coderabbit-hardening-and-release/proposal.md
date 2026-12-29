# Proposal: `004-coderabbit-hardening-and-release`

## Motivation

Before merging PR #1 and publishing the inaugural `v0.1.0` release, CodeRabbit identified 18 concrete findings (4 Major + 14 Minor) spanning:

- `blood-drift-watch.yml` baseline/candidate binary handling, `openspec/project.md` and `SKILL.md` version bumps, issue-closure references, and preserving repair commits on `chore/blood-drift-*` branches.
- `update-compat-matrix.py` failure persistence and 3-state badge accuracy (`Verified` brightgreen only when all skills pass).
- `sig-diff.py` refusing to fall back to the candidate binary for baseline signatures.
- `validate-skills.py` rejecting malformed YAML scalars (unbalanced quotes, unclosed flow sequences).
- `run-blood-examples.sh` discovering declared `metadata.examples` entries directly instead of relying on a blind glob.
- `install.sh` / `install.ps1` atomic sibling staging + backup swap (and avoiding unbound `BASH_SOURCE[0]` when piped via `curl | bash`).
- Per-symbol `metadata.sig-anchors` grounding across all 4 skills and aligning `blood-backend-api/references/*.md` with authentic `v0.0.26` APIs.
- `json-cursor-router` full-document JSON validation prior to `Cursor.field` extraction.
- `.release-please-manifest.json` starting at `0.0.0` so Release Please cuts `v0.1.0` cleanly on merge of PR #1.

## Scope

Resolve every actionable CodeRabbit finding, record live Blood `v0.0.26` `std.sig`/`pkg.sig` SHA-256 digests and `2`-example pass counts, merge PR #1, verify `blood-drift-watch.yml` live on `main`, and cut attested release `v0.1.0`.

## Success Metrics

- Zero open bugs from CodeRabbit's 18 findings.
- `CI` passes 100% green on PR #1 with real `std.sig` / `pkg.sig` SHA-256 hashes in `compatibility.json`.
- Live `blood-drift-watch.yml` `workflow_dispatch` succeeds on `main`.
- Release `v0.1.0` published with verified `SHA256SUMS.txt` and SLSA build provenance attestations.
