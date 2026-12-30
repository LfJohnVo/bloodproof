# Signature Drift Tracker Specification

## Purpose

Detect new releases of `anomalyco/blood`, quantify breaking changes across `std.sig` and `pkg.sig`, keep the live compatibility matrix in `README.md` trustworthy, and generate actionable drift reports for coding agents.

## Requirements

### Requirement: Scheduled Upstream Release Detection

`.github/workflows/blood-drift-watch.yml` MUST run every 30 minutes (`13,43 * * * *` UTC), away from the start of the hour, when GitHub delays or drops scheduled runs, and support manual `workflow_dispatch` with optional `target_version` and `force_run` inputs.

- Upstream release queries to `anomalyco/blood` MUST compare the latest release tag against root `BLOOD_VERSION`.
- When `LATEST_TAG == BLOOD_VERSION` and `force_run` is false, the workflow SHALL exit successfully without running full compilation jobs.
- A scheduled run MUST skip a release that already has a `chore/blood-compat-<tag>` or `chore/blood-drift-<tag>` branch. A release whose result is still unknown has no branch, so the next run tries again.
- When `target_version` names a release that does not exist, the workflow MUST fail before it reports anything about it.

#### Scenario: No new upstream release exits early

- **WHEN** the latest `anomalyco/blood` release tag matches `BLOOD_VERSION` and `force_run` is false
- **THEN** the workflow SHALL terminate cleanly within 10 seconds with zero unnecessary toolchain downloads.

### Requirement: Signature Diff and Skill Impact Mapping

When a new Blood version is evaluated, `scripts/sig-diff.py` MUST compare `share/skill/std.sig` and `share/skill/pkg.sig` between the baseline and candidate versions. It MUST fail when either file is missing.

- Output MUST classify added, removed, and modified signatures for every kind of definition in those files, including `const`, `layer`, `bundle`, and `shareable` or `linear` items.
- Impact analysis MUST map removed or modified signatures against every symbol a skill teaches: its `metadata.sig-anchors` plus the symbols cited in `SKILL.md` and `references/*.md`.
- A change to a symbol that no skill teaches MUST count in the totals only. It MUST NOT list a skill as impacted, even when both share a namespace such as `http`.

#### Scenario: Breaking signature change maps to impacted skills

- **WHEN** `std.sig` or `pkg.sig` removes or alters a symbol that a skill anchors or cites
- **THEN** `scripts/sig-diff.py` MUST list the exact affected skill name, symbol, and before/after signature lines in both JSON and Markdown outputs.

### Requirement: Live Compatibility Matrix Update on Green Runs

When all skills pass signature anchor validation, `blood check`, and `blood test` against the candidate release, the repository SHALL generate an automated update PR (`chore/blood-compat-<tag>`).

- `BLOOD_VERSION`, `compatibility.json`, `badges/blood-compat.json`, `skills-manifest.json`, and the bounded table (`<!-- BLOOD_COMPAT_MATRIX:START -->` .. `<!-- BLOOD_COMPAT_MATRIX:END -->`) in `README.md` MUST be regenerated atomically by `scripts/update-compat-matrix.py`.
- The candidate run MUST move each example's `toolchain` pin to the candidate version and re-resolve its `package.lock`, and the PR MUST include both. Blood refuses a pin or a lock of another version.
- The PR title MUST use the `fix(compat):` type, so the verified version reaches `CHANGELOG.md`.
- Any previously open `blood-drift` issue for superseded breakages SHALL be referenced for closure once resolved.

#### Scenario: Green verification updates README matrix and badge

- **WHEN** candidate Blood version `v0.0.27` passes all anchor checks and example tests
- **THEN** `scripts/update-compat-matrix.py` MUST produce a `brightgreen` Shields endpoint payload (`Verified v0.0.27`) in `badges/blood-compat.json` and update the compatibility table in `README.md`.

### Requirement: Idempotent Failure Reporting on Breaking Drift

When any skill fails signature validation or example execution against a candidate Blood release, `main` MUST remain pinned to the last 100% green `BLOOD_VERSION`.

- The workflow MUST create or update a **single** open Issue labeled `blood-drift` and `breaking-change` (no duplicate daily spam) containing the summarized `.sig` diff, impacted skills, compiler logs, and a copy-ready prompt for invoking `blood-migration`.
- The workflow SHOULD also maintain a Draft PR on branch `chore/blood-drift-<tag>` with the diagnostic report attached.
- When the candidate cannot be installed, compared, or tested to the end, or an example's packages cannot be fetched, the workflow MUST report it in the same Issue, with the setup log if there is one. It MUST say that the result is unknown, and MUST NOT leave the `breaking-change` label on the Issue.
- A `package.blood` that the candidate rejects is breaking drift, not an unknown result, even when it stops `blood pkg` before any package is fetched.
- An unfinished run MUST NOT replace what an earlier run reported for the same version.
- The workflow MUST NOT edit or close an Issue that it did not open, even when it has the same labels, nor a PR from a fork whose branch has the same name.

#### Scenario: Repeated breaking check updates existing issue

- **WHEN** a `blood-drift` issue is already open for `v0.0.27` and a scheduled run detects the same failure
- **THEN** the workflow MUST update the existing issue instead of creating a duplicate issue.

#### Scenario: Candidate that cannot be installed is still reported

- **WHEN** `v0.0.27` does not ship `pkg.sig`, so the verification job stops before it runs any example
- **THEN** the workflow MUST create or update the `blood-drift` issue, and `main` MUST remain pinned to the last green version.

#### Scenario: Unfinished run keeps an earlier result

- **WHEN** a run already reported breaking drift for `v0.0.27`, and the next run for `v0.0.27` stops on a network error
- **THEN** the issue MUST keep its title, its labels, and its report.
