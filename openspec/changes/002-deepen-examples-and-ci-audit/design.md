# Design: `002-deepen-examples-and-ci-audit`

## Decisions

1. **Failure-path testing without weakening invariants:** Every error test matches concrete typed failure structs (`std.Malformed`, `std.Overflow`, `std.json.Bad`) and rejects silent catch-alls to keep `blood lint` at `0` findings.
2. **Cross-platform hash stability:** `sha256_dir` in `scripts/update-compat-matrix.py` sorts relative POSIX paths (`str`) explicitly and normalizes `\r\n` → `\n` before hashing.
3. **General OpenSpec change validation:** `scripts/validate-openspec.py` iterates all subdirectories of `openspec/changes/`, requiring `proposal.md`, `design.md`, and `tasks.md` with structured checklist items (`T\d{2}`).
4. **Evidence-backed CI audit:** `docs/ci-security-and-efficiency-audit.md` records both static `github-actions-hardening` findings (with exact line references) and measured `ubuntu-24.04` timings from live GitHub Actions runs on `LfJohnVo/type-o`.
