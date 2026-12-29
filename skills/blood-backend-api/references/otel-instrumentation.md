# OpenTelemetry Instrumentation (`pkg/otel`, `otel.http`)

Instrument boundary handlers and database calls consistently using `otel.http` (including OTLP/gRPC exporter support in Blood `v0.0.26+`).

## Span Lifecycle Rules

1. **Start spans at service entry points:** Name spans `<Service>.<method>` (e.g., `OrderService.get_order`) to keep trace cardinality bounded.
2. **Immediately schedule cleanup:** Write `defer span.end()` on the line right after starting the span so early returns never leak open spans.
3. **Record failures explicitly:** Call `span.record_error(err)` on error branches before returning the mapped `http.Error`.
4. **Never attach secrets or raw SQL parameter values** (tokens, passwords, PII) to span attributes.
5. **Use mock/no-op exporters in unit tests** so `blood test` runs completely offline without requiring an active OTLP collector.
