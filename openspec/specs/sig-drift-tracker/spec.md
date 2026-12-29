# Signature Drift Tracker Specification

## Purpose

Detect daily releases of `anomalyco/blood`, quantify breaking changes across `std.sig` and `pkg.sig`, keep the live compatibility matrix in `README.md` trustworthy, and generate actionable drift reports for coding agents.

## Requirements

### Requirement: Scheduled Upstream Release Detection

`.github/workflows/blood-drift-watch.yml` MUST run on a daily cron schedule (`17 6 * * *` UTC) and support manual `workflow_dispatch` with optional `target_version` and `force_run` inputs.

- Upstream release queries to `anomalyco/blood` MUST compare the latest release tag against root `BLOOD_VERSION`.
- When `LATEST_TAG == BLOOD_VERSION` and `force_run` is false, the workflow SHALL exit successfully without running full compilation jobs.

#### Scenario: No new upstream release exits early

- **WHEN** the latest `anomalyco/blood` release tag matches `BLOOD_VERSION` and `force_run` is false
- **THEN** the workflow SHALL terminate cleanly within 10 seconds with zero unnecessary toolchain downloads.

### Requirement: Signature Diff and Skill Impact Mapping

When a new Blood version is evaluated, `scripts/sig-diff.py` MUST compare `share/skill/std.sig` and `share/skill/pkg.sig` between the baseline and candidate versions (falling back to `blood map --sig` when packaged `.sig` paths move).

- Output MUST classify added, removed, and modified signatures.
- Impact analysis MUST map removed or modified signatures directly against every skill's `metadata.sig-anchors`.

#### Scenario: Breaking signature change maps to impacted skills

- **WHEN** `std.sig` or `pkg.sig` removes or alters a symbol listed in a skill's `metadata.sig-anchors`
- **THEN** `scripts/sig-diff.py` MUST list the exact affected skill name, anchor symbol, and before/after signature lines in both JSON and Markdown outputs.

### Requirement: Live Compatibility Matrix Update on Green Runs

When all skills pass signature anchor validation, `blood check`, and `blood test` against the candidate release, the repository SHALL generate an automated update PR (`chore/blood-compat-<tag>`).

- `BLOOD_VERSION`, `compatibility.json`, `badges/blood-compat.json`, `skills-manifest.json`, and the bounded table (`<!-- BLOOD_COMPAT_MATRIX:START -->` .. `<!-- BLOOD_COMPAT_MATRIX:END -->`) in `README.md` MUST be regenerated atomically by `scripts/update-compat-matrix.py`.
- Any previously open `blood-drift` issue for superseded breakages SHALL be referenced for closure once resolved.

#### Scenario: Green verification updates README matrix and badge

- **WHEN** candidate Blood version `v0.0.27` passes all anchor checks and example tests
- **THEN** `scripts/update-compat-matrix.py` MUST produce a `brightgreen` Shields endpoint payload (`Verified v0.0.27`) in `badges/blood-compat.json` and update the compatibility table in `README.md`.

### Requirement: Idempotent Failure Reporting on Breaking Drift

When any skill fails signature validation or example execution against a candidate Blood release, `main` MUST remain pinned to the last 100% green `BLOOD_VERSION`.

- The workflow MUST create or update a **single** open Issue labeled `blood-drift` and `breaking-change` (no duplicate daily spam) containing the summarized `.sig` diff, impacted skills, compiler logs, and a copy-ready prompt for invoking `blood-migration`.
- The workflow SHOULD also maintain a Draft PR on branch `chore/blood-drift-<tag>` with the diagnostic report attached.

#### Scenario: Repeated breaking check updates existing issue

- **WHEN** a `blood-drift` issue is already open for `v0.0.27` and a scheduled run detects the same failure
- **THEN** the workflow MUST update the existing issue instead of creating a duplicate issue.
