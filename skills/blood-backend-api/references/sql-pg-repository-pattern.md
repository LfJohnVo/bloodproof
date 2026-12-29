# SQL & PostgreSQL Repository Pattern (`pkg/sql`, `pkg/pg`)

Keep persistence strongly typed, injection-proof, and swappable for deterministic CI tests.

## Rules for Safe Queries

1. **Define a `pub service` repository interface** (e.g., `pub service OrderRepo`) so `sql.sqlite`, `sql.pg`, or `pg` drivers stay cleanly isolated behind a boundary layer.
2. **Inspect package capabilities before adding dependencies:** Run `blood pkg search sql` and `blood pkg add sql --dry-run` (or `pg`) to preview exact `caps` grants (`Clock`, `Fs`, `Net`, `Random`).
3. **Bind every parameter safely:** Never interpolate untrusted request values into SQL strings (`"SELECT ... WHERE id = $id"` is forbidden); always use parameterized query bindings.
4. **Provide an in-memory layer for unit tests:** Supply `OrderRepo.Memory` inside `provide { ... }` so CI validates handler logic deterministically without requiring a live PostgreSQL server.
5. **Keep migrations versioned and idempotent** alongside your repository package.
