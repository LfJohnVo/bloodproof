# HTTP Routing & `@derive(http.Api)`

Blood's `pkg/http` package eliminates client/server contract drift by deriving both routers and typed clients from a single `service` block.

## Canonical Service Layout

1. **DTO structs:** Derive `std.Json` (plus `Eq`, `Show` for clean test assertions).
2. **Service trait/block:** Annotate with `@derive(http.Api)` and declare each endpoint with `@http(method = "...", path = "...")`.
3. **Implementation struct:** Hold dependencies (repository interface, pool, clock) on a context struct and implement the service methods cleanly.
4. **In-process tests:** Invoke the derived router via `http.Call.Loopback` to verify serialization, route matching, and HTTP error mapping with zero open TCP ports.

## Error Mapping Guidelines

- Validation failure -> `400 Bad Request`
- Missing record -> `404 Not Found`
- Conflict / constraint violation -> `409 Conflict`
- Unexpected DB failure -> record error on active span, return opaque `500 Internal Server Error` (never leak SQL text or stack internals).
