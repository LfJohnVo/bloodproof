# Executable Verification Specification

## Purpose

Guarantee that every skill published by `LfJohnVo/type-o` is backed by real, compilable, deterministic `.blood` test packages that execute in headless CI.

## Requirements

### Requirement: Mandatory Example Package Backing

Every skill directory under `skills/<skill-name>/` MUST contain at least one Blood package referenced by `metadata.examples`.

- Each referenced example directory MUST exist and contain a `package.blood` manifest declaring `Package { ... }` with explicit minimal `caps`.
- Each referenced example directory MUST contain at least one `*.blood` file with executable `test "..."` or `verify "..."` blocks.

#### Scenario: Skill without executable example is rejected

- **WHEN** a skill omits `metadata.examples` or points to a directory missing `package.blood` or test blocks
- **THEN** `scripts/validate-skills.py --check-structure` MUST exit non-zero.

### Requirement: Headless Deterministic Execution

All CI example packages MUST run cleanly on `ubuntu-24.04` x86-64 runners without GPU access, GUI windows, Docker containers, or external network services.

- Filesystem, clock, stdio, and task side effects MUST be isolated with deterministic providers (`std.sys.MemFs`, `std.sys.Clock.Test`, `Tasks.Deterministic`).
- HTTP and DB examples MUST use in-process or loopback testing (`http.Call.Loopback`, in-memory adapters) with zero external daemon requirements.
- `scripts/run-blood-examples.sh` MUST run both `blood check` and `blood test` for every example package and emit a JSON summary report.

#### Scenario: Passing example emits green verification result

- **WHEN** `scripts/run-blood-examples.sh` executes on a valid Blood toolchain matching `BLOOD_VERSION`
- **THEN** every example MUST pass `blood check` and `blood test` with exit code `0` and record its status and duration in `verification-results.json`.

#### Scenario: Failing example blocks merge and drift advancement

- **WHEN** any example fails `blood check` or `blood test`
- **THEN** `scripts/run-blood-examples.sh` MUST exit non-zero and record the failing skill name, example path, and diagnostic log snippet.

### Requirement: Anti-Shortcut Integrity

Authors and agents MUST NOT weaken invariants, remove `where` refinements, replace assertions with vacuous truths (`assert true`), or delete failing tests to turn CI green.

#### Scenario: Invariant preservation under migration

- **WHEN** a Blood upgrade causes a verification test to fail
- **THEN** remediation MUST adapt API usage to the updated `std.sig`/`pkg.sig` contract while preserving the original invariant strength.
