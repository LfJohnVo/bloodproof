# Anti-Shortcut Guardrails for Formal Verification

Coding agents under pressure to turn CI green frequently take destructive shortcuts. Reject every pattern below during code review.

| Forbidden Shortcut | Why It Breaks Trust | Required Fix |
| :--- | :--- | :--- |
| Replacing `assert inv` with `assert true` | Eradicates verification while keeping test count green. | Fix the violating transition or logic bug. |
| Deleting or widening `where self <= N` | Allows invalid runtime states into domain types. | Validate untrusted inputs via `.check(...)` and handle `None`/`Err`. |
| Reducing `verify` depth to `0` or `1` | Skips multi-step interaction bugs (full/empty/re-open). | Keep depth sufficient to reach boundary states. |
| Hardcoding a passing `seed` | Masks counterexamples discovered by `std.Tape`. | Leave randomized execution enabled and fix the shrunk failure. |
| Removing `#[test]` / `verify "..."` blocks | Silently drops specification coverage. | Adapt API syntax only while preserving every assertion. |

## Verification Audit Question

Before accepting any migration or bug-fix PR touching tests, ask: *"Does the modified test still reject the exact buggy state it was designed to catch?"*
