# Deterministic Test Harnesses

Reliable agent-written tests must produce identical results on every developer laptop and CI runner.

## Pick a Double

Each `provide` block starts these with fresh state, so tests stay independent.

| Host service | In-memory double | Drive it from the test |
| :--- | :--- | :--- |
| `std.sys.Fs` | `std.sys.MemFs` | Seed files with `std.sys.Fs.write(path, bytes)?` |
| `std.sys.Clock` | `std.sys.Clock.Test` | `std.sys.Clock.Test.advance(std.time.nanos(42))` |
| `std.sys.Env` | `std.sys.Env.Test` | `std.sys.Env.Test.set("KEY", "value")` |
| `std.sys.Stdio` | `std.sys.Stdio.Capture` | `std.sys.Stdio.Capture.stdout_text()?` |
| `std.tasks.Tasks` | `std.tasks.Tasks.Deterministic` | Nothing to drive: `all` and `race` run in a reproducible order |

[ledger_tests.blood](../examples/hexagonal-ledger/ledger_tests.blood) uses all five.

## Exercise the Failure Path

These layers hold no state and always answer the same way, which makes error handling testable without a broken disk or terminal:

- `std.sys.Fs.Empty`: a filesystem with no files.
- `std.sys.Stdio.BrokenPipe` and `std.sys.Stdio.Full`: output that fails.
- `std.sys.Stdio.Null`: output that is discarded.
- `std.sys.Clock.Fixed` and `std.sys.Random.Fixed`: constant time and constant randomness.

## Composing Providers in `blood test`

1. **Filesystem:** Wrap every file-reading or config-writing test in `provide { std.sys.MemFs } { ... }` so no state leaks onto the host filesystem and tests run safely in parallel.
2. **Clock:** Advance synthetic timestamps explicitly instead of calling real sleep or reading UTC wall time.
3. **Structured concurrency:** When testing races, retries, or timeouts, provide `Tasks.Deterministic` so a failing interleaving fails again on the next run.
4. **Stdio:** Capture formatted output at the CLI boundary without polluting test runner logs.

## Harness Anti-Patterns

- Sharing mutable global state across `test "..."` blocks.
- Writing to `/tmp` or relative workspace paths instead of `MemFs`.
- Sleeping to synchronize concurrent tasks.
- Mixing domain math assertions with real I/O setup in the same function.
