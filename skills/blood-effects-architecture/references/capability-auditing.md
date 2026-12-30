# Capability Auditing Guide

Blood enforces least-privilege host access in `package.blood` through the `caps` list and explicit `Dep` and `Grant` entries. When a `provide` needs more than the package declares, `blood check` rejects it with `service_wiring` and names the missing capability.

## What `caps` Covers

- **Values:** `.Fs`, `.Net`, `.Process`, `.Env`, `.Stdio`, `.Tty`, `.Clock`, `.Random`, `.Db`, `.Scheduler`, or `[]` for none.
- **Omitted is not empty.** Without the field, your own workspace gets every capability, while a project that fetches the package grants none. Always write the list.
- **A layer you define needs the capability of every host service it `needs`,** even when tests only provide a double. `AuditSink.Stdout` in [ledger_tests.blood](../examples/hexagonal-ledger/ledger_tests.blood) `needs { std.sys.Stdio }`, so [package.blood](../examples/hexagonal-ledger/package.blood) declares `.Stdio`.
- **A function that only declares `needs { std.sys.Fs }` needs none,** because its caller supplies the service. The same package reads and writes files without `.Fs`.
- **In-memory doubles need none:** `MemFs`, `Clock.Test`, `Env.Test`, and `Stdio.Capture` work under `caps: []`.
- **`test_caps` adds capabilities for tests only.** Use it when a test must provide `std.sys.Host`, instead of widening `caps`.

## Layer-by-Layer Capability Matrix

| Layer | Allowed `needs` | `package.blood` `caps` | Rationale |
| :--- | :--- | :--- | :--- |
| Domain / Core | None (pure functions) | `[]` | Maximizes testability, memoization, and auditability. |
| Storage Adapter | `std.sys.Fs` | `[.Fs]` (app root) | Disk access confined to repository boundary; tests swap in `MemFs`. |
| Time Adapter | `std.sys.Clock` | `[.Clock]` (app root) | Prevents hidden nondeterminism; tests inject `Clock.Test`. |
| CLI / Output | `std.sys.Stdio` | `[.Stdio]` | Output captured cleanly via `Stdio.Capture` in tests. |
| Network Adapter | `std.sys.Net` | `[.Net]` (app root) | Sockets isolated behind service interfaces. |

## Dependencies

1. A direct dependency gets at most the capabilities in its `Dep { caps: [...] }`, and your own `caps` is the ceiling for all of them.
2. A transitive dependency that touches the host needs a `Grant { via: ["direct", "transitive"], source: .Blood, caps: [...] }` in your manifest. `source` is required since `v0.0.27`, and `v0.0.26` rejects it.
3. Put test-only packages in `test_deps`: projects that depend on yours never fetch them.
4. Widen your own `caps` before adding a package, because `blood pkg add NAME` stops with `cannot grant` when it needs more than you declare. After that it prints the `Dep` and `Grant` entries to add and leaves `package.blood` as it was: copy them in and run `blood pkg lock`. The `--caps` flag covers only the direct dependency.

## PR Review Audit Steps

1. Reject a `package.blood` that omits `caps`.
2. Confirm every new entry in `caps: [...]` traces directly to a boundary adapter and not a domain helper: remove it and `blood check` must fail.
3. Check every `Dep { ... }` entry for `allow_ffi: true` and `allow_callbacks: [...]`; require written justification in the PR description.
4. Verify tests use `provide { ... }` doubles instead of relying on ambient host permissions.
5. Confirm pure utility packages remain `caps: []`.
