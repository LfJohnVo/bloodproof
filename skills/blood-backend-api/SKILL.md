---
name: blood-backend-api
description: Build typed, observable Blood HTTP and SQL services with pkg/http, pkg/sql, pkg/pg, pkg/otel, and std.json. Use when designing APIs, repository layers, telemetry wrappers, or in-process tests.
license: MIT
compatibility: Requires Blood toolchain v0.0.27+ (blood check, blood lint, blood test, blood pkg). CI verifies on Linux x86-64.
allowed-tools: Read Glob Grep Bash
metadata:
  author: LfJohnVo
  repository: https://github.com/LfJohnVo/bloodproof
  version: "0.2.0"
  verified-blood-version: "v0.0.27"
  token-budget: "1800"
  sig-anchors: "http,http.Status,http.Call.Loopback,sql,sql.Db,sql.sqlite.Memory,pg,otel,std.Json,std.Log,std.Malformed,std.NotFound,std.Overflow,std.SecureMap,std.bytes.of_str,std.json,std.json.Cursor,std.sys.Clock,std.sys.Host,std.sys.IoError,std.sys.Random,crypto.Crypto,tls.Disabled,tls.Tls,tls.Unaudited,tls.openssl.Live"
  examples: "examples/orders-http-sqlite,examples/observable-order-api,examples/json-cursor-router"
---

# Blood Backend API (`http`, `sql`, `pg`, `otel` & `std.json`)

> Assumes baseline Blood syntax from the official skill (`~/.blood/default/share/skill/SKILL.md` or `blood guide language`). Use this skill for typed API contracts, service layers, telemetry, `std.json` cursors, and in-process tests.

## When to Use & Prerequisite

- Exposing a typed service over HTTP with `@derive(http.Api)` and testing it through its generated client.
- Persisting through `sql.Db`, so SQLite, PostgreSQL, and in-memory databases stay interchangeable.
- Wrapping services with forwarding layers, or scanning untrusted payloads zero-copy via `std.json.Cursor`.
- **Prerequisite:** Find packages with `blood pkg search http`. Look up signatures with `blood map --sig 'std.json.*'` from inside a package, or in `~/.blood/default/share/skill/{std,pkg}.sig`.

## Core Rules

1. **Separate contracts from drivers.** Define a `pub service`, then implement it in a layer that `needs { sql.Db }` and in an in-memory layer for tests.
2. **Let `@derive(http.Api)` route.** It generates the app, a typed client, and the error mapping. Give your own error type an `impl http.Status`.
3. **Bind SQL values with the `sql"..."` literal.** `sql"... WHERE id = $id"` sends `id` as a parameter; the same text in a plain string pastes it into the statement.
4. **Compose observability via forwarding layers.** Add `layer S.Observed: S needs { S, std.sys.Clock } { ... .. }` instead of editing business logic.
5. **Keep request data away from traps.** An overflow or a bad index exits the whole server process. Use `checked_add` and `v.get(i)?`.
6. **Test in-process.** Provide `sql.sqlite.Memory`, `http.Call.Loopback`, `std.sys.Clock.Test`, and `std.sys.Random.Fixed`.

## Canonical Pattern

From [orders.blood](examples/orders-http-sqlite/orders.blood), which also holds the SQL layer:

```blood
@derive(http.Api)
pub service Orders {
    @http.get(path: "/orders/{id}")
    fn get(id: i64) -> Order fails { std.NotFound, OrderError }

    @http.post(path: "/orders", status: 201)
    @http.body(draft)
    fn place(draft: Order.Draft) -> Order fails { OrderError }
}
```

Its test, from [orders_tests.blood](examples/orders-http-sqlite/orders_tests.blood):

```blood
test "a placed order can be read back through the typed client" {
    provide { std.sys.Clock.Test, std.sys.Random.Fixed, sql.sqlite.Memory, Orders.Sql, Orders.Http.App, http.Call.Loopback } {
        create_schema()?
        let api = Orders.Http.Client { base: "http://local" }
        let placed = api.place(Order.Draft { customer: "ada", total_cents: 1990 })?
        assert placed.total_cents == 1990
        assert api.get(placed.id)? == placed
    }
}
```

## Agent Guardrails (Anti-Shortcuts)

- **Never build SQL from request data** with a plain string, `sql.frag`, or `sql.unsafe_raw`.
- **Never use unseeded `Map` for untrusted request keys**; use `std.SecureMap` instead.
- **Never require external Postgres or OTLP collector daemons** in unit tests; inject in-memory layers.
- **Never swallow `std.json.Bad`** with blank defaults. Derived handlers answer `422`; hand-written parsers must return an explicit `4xx`.
- **Never call Blood TLS or `sql.pg` production-ready.** Upstream labels their cryptography pre-alpha and unaudited.

## Verification Loop

```bash
cd examples/orders-http-sqlite && blood pkg fetch
blood map --sig 'http.Status'
blood check && blood lint && blood test
```

## Progressive Disclosure Index

| File | Open When |
| :--- | :--- |
| [references/http-routing-and-derive.md](references/http-routing-and-derive.md) | Deriving routes, mapping errors to statuses, avoiding traps |
| [references/sql-pg-repository-pattern.md](references/sql-pg-repository-pattern.md) | Writing bound queries, migrations, and SQL test doubles |
| [references/otel-instrumentation.md](references/otel-instrumentation.md) | Choosing between `otel`, `otel.http`, and `otel.grpc` |
| [examples/orders-http-sqlite/package.blood](examples/orders-http-sqlite/package.blood) | Granting `http` and `sql.sqlite` exactly the capabilities they need |
| [examples/observable-order-api/order_api_tests.blood](examples/observable-order-api/order_api_tests.blood) | Forwarding telemetry layer and `std.SecureMap` without packages |
| [examples/json-cursor-router/cursor_router_tests.blood](examples/json-cursor-router/cursor_router_tests.blood) | Zero-copy `std.json.Cursor` dispatcher |
