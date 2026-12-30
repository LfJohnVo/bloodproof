# SQL & PostgreSQL Repository Pattern (`pkg/sql`, `pkg/pg`)

Keep persistence strongly typed, injection-proof, and swappable for deterministic CI tests. The complete program behind this page is [orders.blood](../examples/orders-http-sqlite/orders.blood).

## Rules for Safe Queries

1. **Put a `pub service` between handlers and SQL.** Implement it in a layer that `needs { sql.Db }`. The same layer then runs on `sql.sqlite.Memory` in tests and on `sql.sqlite.Open` or `sql.pg` elsewhere.
2. **Bind every value with the `sql"..."` literal.** In `sql"... WHERE id = $id"`, `$id` becomes a bound parameter, and so does `${draft.customer}`. A plain `"... WHERE id = $id"` string pastes the value into the statement, which is an injection hole.
3. **Paste only text you wrote.** `sql.frag(text)` and `sql.unsafe_raw(text)` insert raw SQL: keep them for fixed fragments such as `"DESC"`, never for request values.
4. **Decode rows into structs** with `@derive(sql.Row)`, which matches columns by name. Pick the call by the rows you expect: `query_opt<T>()` for zero or one, `query_one<T>()` for exactly one, `query_as<T>()` for many, `returning_one<T>()` after `INSERT ... RETURNING`.
5. **Translate `sql.Error` at the layer boundary** into your own error type, so handlers never expose SQL text.
6. **Treat migrations as forward-only.** `sql.migrate` runs each new version in its own transaction and stores its checksum. Editing an applied version fails with `MigrationMismatch`, so add a new version instead.

## Capabilities to Grant

| Package | `caps` it declares |
| :--- | :--- |
| `sql` | `.Clock` |
| `sql.sqlite` | `.Clock`, `.Fs`, `.Random`, `.Stdio` |
| `pg`, `sql.pg` | `.Clock`, `.Fs`, `.Net`, `.Random` |

Confirm them for your toolchain with `blood pkg search sql`. Widen your own `caps` to cover them first: until then `blood pkg add sql.sqlite` stops with `cannot grant`. After that it prints the `Dep` and `Grant` entries to copy into `package.blood`; then run `blood pkg lock`. [package.blood](../examples/orders-http-sqlite/package.blood) shows the finished result.

Since `v0.0.27`, the program picks its TLS and cryptography. `sql.pg.Open` and `sql.pg.Pooled` need `tls.Tls` and `crypto.Crypto`, and `http.Client.Live` needs `tls.Tls`. Provide them in `main` or the test: `tls.Unaudited` is the pure-Blood backend, `tls.openssl.Live` uses OpenSSL, and `tls.Disabled` refuses every handshake, for plain-text connections only. A package that names `tls.Tls` also needs its own `Dep` on `tls`.

## Test Doubles

- `sql.sqlite.Memory` runs the real SQL against a fresh in-memory database. Since `v0.0.27` it needs `std.sys.Random` besides `std.sys.Clock`: provide `std.sys.Random.Fixed`. Prefer it: it catches wrong column names and broken statements.
- `sql.Recorder(dialect)` records every call, for tests about which statements were sent.
- An in-memory layer of your own service keeps handler tests independent of SQL.

> Upstream labels the cryptography and TLS behind `sql.pg` as early pre-alpha and unaudited: do not use them in production.
