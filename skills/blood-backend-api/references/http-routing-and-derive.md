# HTTP Routing, JSON Validation & Layered Handlers (`pkg/http`, `std.json`)

`pkg/http` provides HTTP/1.1 and HTTP/2 clients and servers, routing, OpenAPI, SSE, and WebSockets. The complete program behind this page is [orders.blood](../examples/orders-http-sqlite/orders.blood), with [its entry point](../examples/orders-http-sqlite/main.blood) and [its tests](../examples/orders-http-sqlite/orders_tests.blood).

> Upstream labels the TLS and cryptography in `pkg/http` as early pre-alpha and unaudited. Terminate TLS in a proxy you trust.

## Canonical Service Layout

1. **DTO structs:** Derive `std.Json`, and add `Eq` and `Show` when a test compares or prints them.
2. **Service:** Put `@derive(http.Api)` on a `pub service`. `@http.get(path: "/orders/{id}")` fills parameters by name, `@http.body(draft)` decodes a JSON body, and `status: 201` sets the success status.
3. **Generated layers:** `Orders.Http.App` answers requests and `Orders.Http.Client { base: ... }` is a typed client for the same routes.
4. **Entry point:** `main` provides `std.sys.Host`, your layers, and `Orders.Http.App`, then serves them.

## Entry Point

Name `main` in `package.blood`, as in `entry: "orders_http_sqlite.main"`, so that `blood run` and `blood build -o app` find it. From [main.blood](../examples/orders-http-sqlite/main.blood):

```blood
pub fn main() fails { http.RouteConflict, sql.Error, std.sys.IoError } {
    provide { std.sys.Host, sql.sqlite.Open("orders.db", sql.sqlite.OpenOptions {}), Orders.Sql, Orders.Http.App } {
        create_schema()?
        let listener = http.listen(8080)?
        defer { std.sys.Net.close(move listener) ?? () }
        let signals = std.sys.Signals.open([.Int, .Term])?
        defer signals.close() ?? ()
        std.sys.Stdio.eprintln("Orders API on http://127.0.0.1:8080")
        http.serve_on_signals(listener, signals, http.ServeOptions {}, { _ => .Continue })?
    }
}
```

- **Stop cleanly.** `http.serve_on_signals` returns on Ctrl+C or SIGTERM, after open requests get up to 5 seconds (`drain_ms`). Then `main` ends normally and the database closes. With plain `http.serve(8080)?`, the signal kills the process.
- **Bind before you announce.** `http.listen` fails if the port is taken, so the message only appears once the server can answer.
- **Listen beyond this machine only on purpose.** `http.listen` accepts local connections only. In a container, use `http.listen_on(http.ANY_ADDR, 8080)?`.

## Error Mapping of Derived Handlers

| Failure | Status |
| :--- | :---: |
| Body is not the expected JSON | `422` |
| `std.Malformed`, `std.Overflow` | `400` |
| `std.NotFound` | `404` |
| `std.sys.IoError` | `500` |
| Your own error type | Whatever its `impl http.Status` returns |

Every error in a route's `fails` needs an `http.Status` mapping, or the package does not check. Return an opaque `500` for unexpected database failures and record the cause in a telemetry layer: never send SQL text or stack internals to the client.

## Traps Stop the Server

A trap in a handler (integer overflow, a bad index, a broken `requires`) exits the whole process with status `101`, skips `defer`, and drops every open connection. For values that come from a request:

- Use `checked_add` and similar calls, which fail with `std.Overflow`, instead of `+`.
- Use `v.get(i)?`, or `v.get_view(i)` to borrow, instead of indexing.
- Turn raw input into a refined type with `Type.check(...)` before calling a function that has `requires`.

## Hand-Written Parsers

- **Validate the full payload before scanning it.** Call `std.json.format_pretty(body)?` or `std.json.decode<T>(body)?` before `std.json.Cursor.new(std.bytes.of_str(body))`, so malformed trailing members cannot slip past early field reads.
- **Use `std.SecureMap<K, V>` for request-controlled keys.** It needs `std.sys.Random` and can fail with `std.sys.IoError`, while an unseeded `Map` is open to hash-flooding.

## In-Process Tests

- `http.Call.Loopback` hands each request to the app without opening a socket.
- Use the typed client for success paths, `http.call(.Post, path, headers, body)` for malformed requests, and `http.call_req(http.TestReq.get(path))` when the test reads the response body.
