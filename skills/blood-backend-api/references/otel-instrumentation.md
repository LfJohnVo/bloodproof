# OpenTelemetry Instrumentation (`pkg/otel`, `otel.http`, `otel.grpc`)

Instrument boundary handlers and repository calls with forwarding layers, then export through Blood's first-party `otel` packages.

## Choose the Package

`v0.0.26` moved everything that talks HTTP out of `otel` and into `otel.http`.

| Package | What it holds | `caps` it declares |
| :--- | :--- | :--- |
| `otel` | Spans, sampling, W3C trace context and baggage, OTLP codecs | `.Clock`, `.Env`, `.Random` |
| `otel.http` | OTLP/HTTP exporter, trace headers for `http.Client`, batched `std.Log` sink | `.Clock`, `.Env`, `.Fs`, `.Net`, `.Process`, `.Random`, `.Scheduler`, `.Stdio` |
| `otel.grpc` | OTLP/gRPC exporter | `.Clock`, `.Env`, `.Fs`, `.Net`, `.Process`, `.Random`, `.Scheduler` |

Add only `otel` when the process records spans and something else exports them. Confirm the list for your toolchain with `blood pkg search otel`.

## Forwarding Layer Telemetry Pattern

1. **Wrap services without touching domain logic:** `pub layer OrderRepo.Observed: OrderRepo needs { OrderRepo, std.sys.Clock } { ... .. }` intercepts selected operations and forwards the rest. [order_api_tests.blood](../examples/observable-order-api/order_api_tests.blood) has a complete one.
2. **Declare the capability the wrapper needs.** A layer in your package that `needs { std.sys.Clock }` requires `.Clock` in `caps`, even when tests only provide `std.sys.Clock.Test`.
3. **Measure latency deterministically in tests:** Read `std.sys.Clock.now()` inside `provide { std.sys.Clock.Test, ... }`, so tests never rely on wall-clock sleeps.
4. **Never attach secrets or raw SQL parameter values** (tokens, passwords, PII) to telemetry attributes.
5. **Keep unit tests offline:** Provide an in-memory or no-op sink during `blood test` rather than a running OTLP collector.
