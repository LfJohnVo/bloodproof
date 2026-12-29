# Capability Auditing Guide

Blood enforces least-privilege host access in `package.blood` through the `caps` list and explicit `Dep` flags.

## Layer-by-Layer Capability Matrix

| Layer | Allowed `needs` | `package.blood` `caps` | Rationale |
| :--- | :--- | :--- | :--- |
| Domain / Core | None (pure functions) | `[]` | Maximizes testability, memoization, and auditability. |
| Storage Adapter | `std.sys.Fs` | `[.Fs]` (app root) | Disk access confined to repository boundary; tests swap in `MemFs`. |
| Time Adapter | `std.sys.Clock` | `[.Clock]` (app root) | Prevents hidden nondeterminism; tests inject `Clock.Test`. |
| CLI / Output | `std.sys.Stdio` | `[.Stdio]` | Output captured cleanly via `Stdio.Capture` in tests. |
| Network Adapter | `std.sys.Net` | `[.Net]` (app root) | Sockets isolated behind service interfaces. |

## PR Review Audit Steps

1. Confirm every new entry in `caps: [...]` traces directly to a boundary adapter and not a domain helper.
2. Check every `Dep { ... }` entry for `allow_ffi: true` and `allow_callbacks: [...]`; require written justification in the PR description.
3. Verify tests use `provide { ... }` mocks instead of relying on ambient host permissions.
4. Confirm pure utility packages remain `caps: []`.
