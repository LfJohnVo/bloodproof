# SQL & PostgreSQL Repository Pattern (`pkg/sql`, `pkg/pg`)

Keep persistence strongly typed, injection-proof, and swappable for deterministic CI tests.

## Rules for Safe Queries

1. **Use `@derive(sql.Row)` on query result structs** so column mismatches surface early and mapping stays uniform.
2. **Bind every parameter with positional placeholders (`$1`, `$2`, ...):**
   - Safe: `pool.query_row("SELECT id, customer, total_cents FROM orders WHERE id = $1", [id])`
   - Forbidden: `"SELECT ... WHERE id = {id}"`
3. **Wrap multi-row writes in transactions** at the repository boundary; never issue partial debit/credit updates across separate autocommit statements.
4. **Separate the repository contract from `pg.Pool`:** Inject a lightweight in-memory repository in unit tests so CI validates API behavior without requiring a live PostgreSQL server.
5. **Keep migrations versioned and idempotent** alongside your repository package.
