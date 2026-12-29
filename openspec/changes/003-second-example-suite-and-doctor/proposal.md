# Proposal: `003-second-example-suite-and-doctor`

## Motivation

Adding a second focused, executable `.blood` package per skill doubles live compiler coverage on `anomalyco/blood` `v0.0.26` and exercises higher-order patterns (`str.split`/`Option` config parsing, multi-layer forwarding middleware stacks, mutual-exclusion lease protocol verification with `@budget(max_heap_allocs: 0)`, and zero-copy `std.json.Cursor` request routing). Adding `scripts/doctor.py` gives contributors and agents a single command for local repository health checks.

## Scope

- OpenSpec change `003-second-example-suite-and-doctor/` (`proposal.md`, `design.md`, `tasks.md`).
- Second executable `.blood` package for each of the 4 skills (bringing total live-verified Blood packages from `4` to `8`).
- `scripts/doctor.py` unified local verification command referenced in `README.md` and `CONTRIBUTING.md`.
- Expanded integration tests in `tests/test_tooling.py` covering `sig-diff.py` → `update-compat-matrix.py` end-to-end drift transitions and `scripts/doctor.py`.

## Success Metrics

- All 8 `.blood` packages pass `blood check`, `blood lint` (`0` findings), and `blood test` on `ubuntu-24.04` (`blood 0.0.26`).
- Every `SKILL.md` stays well under the 1,500-token target.
- `compatibility.json` and `README.md` record real `std.sig` / `pkg.sig` SHA-256 digests and `2` passing examples per skill.
- `python scripts/doctor.py` exits `0` with a concise summary table.
