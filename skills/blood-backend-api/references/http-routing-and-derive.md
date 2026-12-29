# HTTP Routing, JSON Validation & Layered Handlers (`pkg/http`, `std.json`)

Blood's `pkg/http` package provides HTTP/1.1 and HTTP/2 clients/servers, routing, OpenAPI, SSE, and WebSockets. Combine it with `std.json` and Blood's `service`/`layer` composition for testable services.

## Canonical Service Layout

1. **DTO structs:** Derive `@derive(std.Json, Eq, Show)` for typed JSON encoding/decoding and test assertions.
2. **Validate full payloads before selective scanning:** Call `std.json.format_pretty(body)?` (or `std.json.decode<T>(body)?`) before using `std.json.Cursor.new(std.bytes.of_str(body))` so trailing malformed members cannot slip through early-field extraction.
3. **Untrusted key safety:** Use `std.SecureMap<K, V>` (requiring `needs { std.sys.Random }` and propagating `std.sys.IoError`) instead of unseeded `Map` for request-controlled keys.
4. **In-process tests:** Exercise response builders and layered service handlers directly inside `provide { std.sys.Clock.Test, Repo.Memory, Repo.Observed }` with zero open TCP ports.

## Error Mapping Guidelines

- Validation / `std.json.Bad` failure -> `400 Bad Request`
- Domain rule violation (e.g., zero charge amount) -> `422 Unprocessable Entity`
- Missing record -> `404 Not Found`
- Unexpected DB failure -> record error via telemetry layer, return opaque `500 Internal Server Error` (never leak SQL text or stack internals).
