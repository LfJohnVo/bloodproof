# Proposal: `002-deepen-examples-and-ci-audit`

## Motivation

Wave 1 proved all 4 skills compile, pass `blood lint`, and execute cleanly against real `anomalyco/blood` `v0.0.26` (`#9278c48e`). To strengthen real-world trustworthiness and CI governance:

1. Expand each skill's executable `.blood` package with realistic failure-path, boundary, and security assertions (`std.Malformed`, `std.Overflow`, `std.sys.Env.Test` isolation, exact `where` boundaries, `std.json.Bad` recovery, and `std.SecureMap` HashDoS protection).
2. Extend `scripts/validate-openspec.py` to validate **every** directory under `openspec/changes/*` rather than hardcoding `001-bootstrap-blood-skills`.
3. Add regression unit tests for `validate-openspec.py` and cross-platform `sha256_dir` determinism (catching Windows vs Linux path sorting differences found during live CI run `52437405826`).
4. Publish a live `github-actions-hardening` and `github-actions-efficiency` audit report under `docs/ci-security-and-efficiency-audit.md`.

## Scope

- OpenSpec change `002-deepen-examples-and-ci-audit/` (`proposal.md`, `design.md`, `tasks.md`).
- Expanded test blocks in all 4 `skills/*/examples/*/*_tests.blood` packages.
- Multi-change validation in `scripts/validate-openspec.py` and additional tests in `tests/test_tooling.py`.
- Security & efficiency audit document `docs/ci-security-and-efficiency-audit.md`.

## Success Metrics

- Zero lint findings and `100%` passing tests across all expanded `.blood` suites on `ubuntu-24.04` (`blood 0.0.26`).
- `scripts/validate-openspec.py` enforces contract completeness on every change under `openspec/changes/*`.
- All unit tests pass on both Windows and Linux with identical `skills-manifest.json` SHA-256 digests.
