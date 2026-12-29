---
name: blood-backend-api
description: Build observable Blood HTTP and DB services using pkg/http, pkg/sql, pkg/pg, pkg/otel, and std.json. Use when designing typed APIs, repository layers, telemetry wrappers, or in-process tests.
license: MIT
compatibility: Requires Blood toolchain v0.0.26+ (blood check, blood lint, blood test) on x86-64.
allowed-tools: Read Glob Grep Bash
metadata:
  author: LfJohnVo
  repository: https://github.com/LfJohnVo/type-o
  version: "0.1.0"
  verified-blood-version: "v0.0.26"
  token-budget: "1800"
  sig-anchors: "http,sql,pg,otel,std.json,std.json.Cursor,std.SecureMap,std.sys.Clock"
  examples: "examples/observable-order-api,examples/json-cursor-router"
---

# Blood Backend API (`http`, `sql`, `pg`, `otel` & `std.json`)

> Assumes baseline Blood syntax from `~/.blood/share/skill/SKILL.md`. Use this skill strictly for typed API contracts, repository service/layer separation, forwarding telemetry middleware, `std.json` encoding/cursors, and zero-daemon in-process testing.

## When to Use & Prerequisite

- Structuring HTTP/DB services that cleanly swap `pkg/sql` / `pkg/pg` / `pkg/http` / `pkg/otel` production layers with fast in-memory test layers.
- Deriving JSON serialization with `@derive(std.Json, Eq, Show)` and scanning untrusted payloads zero-copy via `std.json.Cursor`.
- Wrapping repository services with forwarding middleware layers (`layer S.Observed: S needs { S, std.sys.Clock } { ... .. }`).
- **Prerequisite:** Verify available packages and signatures locally with `blood pkg search http`, `blood map --sig 'std.json.*'`, or `~/.blood/share/skill/{std,pkg}.sig`.

## Core Rules

1. **Separate repository contracts from drivers.** Define a `pub service OrderRepo` interface so production `sql`/`pg` adapters and test `OrderRepo.Memory` layers stay interchangeable.
2. **Compose observability via forwarding layers.** Wrap `OrderRepo` using `layer OrderRepo.Observed: OrderRepo needs { OrderRepo, std.sys.Clock } { ... .. }` without modifying business logic.
3. **Prefer `std.json.Cursor` for selective reads.** Use `@derive(std.Json, Eq, Show)` for typed DTOs and `std.json.Cursor.new(std.bytes.of_str(s))` for allocation-free field extraction.
4. **Never interpolate untrusted inputs into SQL or headers.** Always bind parameters in `pkg/sql` / `pkg/pg` and validate IDs before routing.
5. **Test handlers in-process without external daemons.** Exercise response builders and layered services directly inside `provide { std.sys.Clock.Test, Repo.Memory, Repo.Observed }`.

## Canonical Pattern

Typed DTO with `@derive(std.Json, Eq, Show)`, repository service, and forwarding telemetry layer. See [examples/observable-order-api/order_api_tests.blood](examples/observable-order-api/order_api_tests.blood):

```blood
@derive(std.Json, Eq, Show)
pub struct Order { pub id: u64, pub customer: str, pub total_cents: u64 }

pub layer OrderRepo.Observed: OrderRepo needs { OrderRepo, std.sys.Clock } {
    fn find_by_id(id: u64) -> Option<Order> {
        let _start = std.sys.Clock.now()
        OrderRepo.find_by_id(id)
    }
    ..
}
```

## Agent Guardrails (Anti-Shortcuts)

- **Never interpolate user input into SQL strings**—always bind parameters in `sql`/`pg`.
- **Never use unseeded `Map` for untrusted request keys**; use `std.SecureMap` instead.
- **Never require external Postgres or OTLP collector daemons** in unit tests; inject in-memory layers.
- **Never swallow `std.json.Bad` errors** with blank defaults; return explicit `400 Bad Request` responses.

## Verification Loop

```bash
blood pkg search otel
blood map --sig 'std.json.*'
cd examples/observable-order-api && blood check && blood lint && blood test
```

Inspect `package.blood` to ensure network and FFI flags stay minimal and explicit.

## Progressive Disclosure Index

| File | Open When |
| :--- | :--- |
| [references/http-routing-and-derive.md](references/http-routing-and-derive.md) | Designing `pkg/http` routing and typed response builders |
| [references/sql-pg-repository-pattern.md](references/sql-pg-repository-pattern.md) | Structuring `pkg/sql` / `pkg/pg` parameterized repositories |
| [references/otel-instrumentation.md](references/otel-instrumentation.md) | Configuring `pkg/otel` / `otel.http` / `otel.grpc` telemetry layers |
| [examples/observable-order-api/package.blood](examples/observable-order-api/package.blood) | Checking zero-daemon API example manifest |
| [examples/observable-order-api/order_api_tests.blood](examples/observable-order-api/order_api_tests.blood) | Inspecting the full `@derive(std.Json)` + forwarding layer test suite |
| [examples/json-cursor-router/cursor_router_tests.blood](examples/json-cursor-router/cursor_router_tests.blood) | Zero-copy `std.json.Cursor` request dispatcher & error mapping |
