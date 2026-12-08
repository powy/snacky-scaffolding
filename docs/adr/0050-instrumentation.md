# ADR-0050: Instrumentation: OpenTelemetry, with correlated structured logs

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Backend

Observability has three levels: **instrumentation** in the application (what is recorded and how), a **platform** that stores and displays it, and the **queries, dashboards and alerts** built on it. This decision covers only the first. Instrumentation is cheap to add at the start and expensive to retrofit (every service revisited, identifiers propagated, log formats unified after the fact); the platform depends on each project's host and budget and is decided per project (ADR-0051, deferred).

| Option | Pros | Cons |
| --- | --- | --- |
| **OpenTelemetry for traces, metrics and context propagation; a standard Python logging library for logs, with the trace ID added to every line (chosen)** | Vendor-neutral standard: the code stays the same whatever the backend (Grafana stack, Datadog, Honeycomb, Langfuse all accept OTLP); auto-instrumentation for FastAPI, SQLAlchemy and httpx; logs and traces correlated | Python instrumentation packages are still versioned 0.x (beta) and change often; one more set of dependencies; configuration to learn |
| A vendor SDK only (Sentry, Datadog, New Relic agent) | Fastest path to dashboards and alerts; one tool | Instrumentation tied to one vendor; changing vendor means re-instrumenting; free tiers limited |
| Structured logs only, no tracing | Simplest; already required by Default Content (C10) | No view of a request's path across the API, database and external calls; slow requests are hard to explain |
| Prometheus client for metrics plus separate logging | Very widespread for metrics | Several unrelated mechanisms; no traces; metrics not correlated with requests |

**Justification.** OpenTelemetry applies to monitoring the same principle as the authentication decisions: keep control of what is expensive to migrate (the instrumentation in the code) and make replaceable what can be bought (the backend). Exported data goes nowhere until an endpoint is configured, so the zero-friction start of the foundation is preserved.

**What is instrumented by default.**

- **Traces:** auto-instrumentation of FastAPI (one span per request), SQLAlchemy (one span per query) and httpx (outgoing calls). Long external calls go through a single entry point per integration, like `EmailSender` (ADR-0041), which opens a named span; this is where calls to language models will be traced in projects that use them.
- **Metrics:** the standard request metrics derived from the same instrumentation (rate, errors, duration), plus database pool usage. No custom business metrics in the foundation.
- **Logs:** JSON, one line per event, with `request_id` (Default Content, C10), `trace_id` and `span_id` taken from the current context, so a log line leads to its trace and back. The OpenTelemetry logs signal in Python matured later than traces, so it is not relied on: Python's standard `logging` module, with a JSON formatter, writes the logs, and the trace context is injected into each record. structlog was the alternative: more pleasant to write (`log.info("item_created", item_id=...)`), but the server, SQLAlchemy and the task engine log through the standard module anyway, so two systems would have to be configured and kept to one format. Both produce the same JSON; a project that prefers structlog can add it on top of the standard module without changing the format.
- **Errors:** unhandled exceptions are recorded on the request span with their type and stack trace.
- **Frontend:** the SPA sends a request ID header on each API call; browser tracing is not included at first.

**Configuration.**

- Standard OpenTelemetry environment variables (`OTEL_SERVICE_NAME`, `OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_TRACES_SAMPLER`), so any backend can be plugged in by configuration alone.
- **Disabled export by default:** without an endpoint, nothing is sent and the overhead is negligible. Tests use the in-memory exporter.
- **Optional dev profile:** a docker compose profile `observability` starts a single all-in-one container bundling a collector, Prometheus, Loki, Tempo and Grafana (Grafana's `docker-otel-lgtm` image). It is never required to run, test or develop the application.

**Discussion.**

- **Sensitive data.** Logs and spans never contain secrets, tokens, passwords or full request bodies. A redaction filter removes known sensitive keys from log records. SQL statements are recorded without bound parameter values. Prompt and response content of model calls is not captured by default; capturing it is an explicit, per-project option, since it is a common way personal data leaks into telemetry.
- **Secrets outside the keys the filter knows.** A filter on key names does not see everything:
  - **Links in emails.** A token placed in the path or after `?` reaches the access logs of every server and proxy that handles the page, and possibly another site through the `Referer` header. Tokens are carried in the URL fragment (`/reset-password#token=…`, C01), which a browser never sends; the page reads it and sends the token in the body of a request. `Referrer-Policy` is part of the security headers (C10). Keeping the token after `?` and filtering the logs was the alternative: our own logs can be filtered, not those of the host's proxy.
  - **Addresses in spans.** Spans record the route template (`/api/orgs/{organization_id}/items`), not the address received, and no query values, for incoming requests and outgoing calls alike. A signed storage URL (ADR-0058) is a secret and is never recorded.
  - **Validation errors and exception text** can contain submitted values; responses and logs follow ADR-0083.
  - **The request identifier** sent by the frontend is untrusted text that ends up in every log line. It is accepted only in a strict format and length; otherwise the server generates one.
  - **Proof.** A unique marker is sent through a password reset, an invitation, an upload and a failing validation; the captured logs and spans are searched for it, and it is not found.
- **Tests on traces.** The in-memory exporter allows assertions such as "this endpoint runs at most N queries", a cheap guard against N+1 queries introduced by agents. A few such tests are part of the example entity (Default Content, C03).
- **Async (ADR-0009).** Trace context follows `contextvars`, so it propagates through `await` without extra code. Background tasks, including the task that sends the email outbox, start their own spans, linked to the request that created the work.
- **Making ADR-0009's main rule visible.** SQLAlchemy instrumentation produces one span per query, not a span for the whole transaction. The unit-of-work helper that opens and commits transactions therefore creates an explicit transaction span; a trace then shows an external call made inside it, which is exactly what ADR-0009 forbids. This span is tested like any other behavior (an external call inside a transaction appears as a child of the transaction span), so the rule can be checked by reading traces instead of code. The test covers a whole signed-in request that calls an external service, from the check at the edge to the reply: no transaction span is open during the call (ADR-0009).
- **Versions.** OpenTelemetry API and SDK packages are stable; instrumentation packages are beta and released together. All are pinned to a matching set and updated as a group through Renovate (ADR-0038).
- **Cost.** Auto-instrumentation adds a small overhead per request and per query. Sampling is configurable through environment variables, so a busy production can record a fraction of traces without code changes; the default in development records everything.
- **What is not here.** Storage, retention, dashboards, alerts, error-tracking services and sampling policy for production belong to ADR-0051. Language-model observability tools (prompt, cost and evaluation tracking) and product analytics are not part of the foundation; projects add them on top of this instrumentation.

**Depends on:** ADR-0006, ADR-0008, ADR-0009, ADR-0041, ADR-0058, ADR-0083. Related: ADR-0051.

## Sources

- [Grafana docker-otel-lgtm (all-in-one OpenTelemetry backend for development)](https://pkg.go.dev/github.com/grafana/docker-otel-lgtm)
- [OpenTelemetry for generative AI (semantic conventions)](https://opentelemetry.io/blog/2024/otel-generative-ai/)
- [OpenTelemetry stability levels](https://oneuptime.com/blog/post/2026-02-06-opentelemetry-stability-levels-stable-beta-alpha/view)
