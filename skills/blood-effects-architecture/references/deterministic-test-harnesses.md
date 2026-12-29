# Deterministic Test Harnesses

Reliable agent-written tests must produce identical results on every developer laptop and CI runner.

## Composing Providers in `blood test`

1. **Filesystem (`std.sys.MemFs`):** Wrap every file-reading or config-writing test in `provide { std.sys.MemFs } { ... }` so no state leaks onto the host filesystem and tests run safely in parallel.
2. **Clock (`std.sys.Clock.Test`):** Advance synthetic timestamps explicitly instead of calling real sleep or reading UTC wall time.
3. **Structured Concurrency (`Tasks.Deterministic`):** When testing races, retries, or timeouts, drive task scheduling deterministically so failures replay from a single seed.
4. **Stdio (`Stdio.Capture`):** Capture formatted output at the CLI boundary without polluting test runner logs.

## Harness Anti-Patterns

- Sharing mutable global state across `test "..."` blocks.
- Writing to `/tmp` or relative workspace paths instead of `MemFs`.
- Using `> 100ms` sleeps to synchronize concurrent tasks.
- Mixing domain math assertions with real I/O setup in the same function.
