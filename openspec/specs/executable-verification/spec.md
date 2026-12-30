# Executable Verification Specification

## Purpose

Guarantee that every skill published by `LfJohnVo/bloodproof` is backed by real, compilable, deterministic `.blood` test packages that execute in headless CI.

## Requirements

### Requirement: Mandatory Example Package Backing

Every skill directory under `skills/<skill-name>/` MUST contain at least one Blood package referenced by `metadata.examples`.

- Each referenced example directory MUST exist and contain a `package.blood` manifest declaring `Package { ... }` with explicit minimal `caps`. Omitting `caps` grants a local package every host capability, so it MUST be rejected.
- Each `package.blood` MUST declare a `version` and pin `toolchain` to the skill's `verified-blood-version`, so the example always runs on the release that CI verified.
- Each referenced example directory MUST contain at least one `*.blood` file with executable `test "..."` blocks.
- Every `examples/*/package.blood` inside a skill MUST be listed in `metadata.examples`; CI runs only listed examples.
- An example that fetches packages (`source: .Blood` or `source: .Git`) MUST commit its `package.lock`.

#### Scenario: Skill without executable example is rejected

- **WHEN** a skill omits `metadata.examples` or points to a directory missing `package.blood` or test blocks
- **THEN** `scripts/validate-skills.py --check-structure` MUST exit non-zero.

#### Scenario: Example without explicit caps is rejected

- **WHEN** an example's `package.blood` omits `caps`, or fetches a package without a committed `package.lock`
- **THEN** `scripts/validate-skills.py --check-structure` MUST exit non-zero and name the example.

#### Scenario: Example without a current toolchain pin is rejected

- **WHEN** an example's `package.blood` omits `version` or `toolchain`, or pins another release than its skill's `verified-blood-version`
- **THEN** `scripts/validate-skills.py --check-structure` MUST exit non-zero and name the example.

### Requirement: Headless Deterministic Execution

All CI example packages MUST run cleanly on `ubuntu-24.04` x86-64 runners without GPU access, GUI windows, Docker containers, or external network services.

- Filesystem, clock, stdio, and task side effects MUST be isolated with deterministic providers (`std.sys.MemFs`, `std.sys.Clock.Test`, `Tasks.Deterministic`).
- HTTP and DB examples MUST use in-process or loopback testing (`http.Call.Loopback`, in-memory adapters) with zero external daemon requirements.
- First-party packages MAY be downloaded with `blood pkg fetch` before the checks. Only packages pinned in a committed `package.lock` qualify.
- `scripts/run-blood-examples.sh` MUST run `blood check`, `blood lint`, and `blood test` for every example package and emit a JSON summary report. It MUST exit with status 2, not 1, when the only problem is that packages could not be fetched.

#### Scenario: Passing example emits green verification result

- **WHEN** `scripts/run-blood-examples.sh` executes on a valid Blood toolchain matching `BLOOD_VERSION`
- **THEN** every example MUST pass `blood check`, `blood lint`, and `blood test` with exit code `0` and record its status and duration in `verification-results.json`.

#### Scenario: Failing example blocks merge and drift advancement

- **WHEN** any example fails `blood pkg fetch`, `blood check`, `blood lint`, or `blood test`
- **THEN** `scripts/run-blood-examples.sh` MUST exit non-zero and record the failing skill name, example path, and diagnostic log snippet.

### Requirement: Anti-Shortcut Integrity

Authors and agents MUST NOT weaken invariants, remove `where` refinements, replace assertions with vacuous truths (`assert true`), or delete failing tests to turn CI green.

#### Scenario: Invariant preservation under migration

- **WHEN** a Blood upgrade causes a verification test to fail
- **THEN** remediation MUST adapt API usage to the updated `std.sig`/`pkg.sig` contract while preserving the original invariant strength.
