# ADR-0065: Calling external services: adapters, timeouts, bounded retries

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** External services

**Why it matters.** A third-party service is eventually slow, unavailable or rate-limited. Without rules, each agent writes its calls differently: no timeout and a request stuck indefinitely, unbounded retries that worsen the provider's outage, a new HTTP client per call, the API key in the logs.

**Rules.**

1. **One adapter per service, behind an interface**, as for email (`EmailSender`, ADR-0041) and files (`FileStorage`, ADR-0055): business code calls `payments.create_charge(...)`, never `httpx.post(...)`. Tests replace the adapter with a fake, without network; changing provider touches one file.
2. **One shared HTTP client per service, with an explicit lifecycle.** One `httpx.AsyncClient` per service, created at process start-up and closed at shutdown: by FastAPI's lifespan in the API, and in the same way by the worker (ADR-0080). It reuses connections; a client created per call opens a new TLS connection each time, and forgotten ones leak. A library with its own transport, such as obstore for storage (ADR-0055), cannot use this client: the obligations of rules 3 and 4 apply to it, set through its own options.
3. **Explicit timeouts, always.** Each adapter sets a short connect timeout (a few seconds) and a read timeout suited to the service: a few seconds for a classic API, one to two minutes for a language model. A zero or infinite timeout is forbidden, checked by a test (no lint rule detects it on a shared client).

   **A total deadline as well.** A read timeout bounds the wait for the next piece of the response, not the call: a service that sends a few bytes every few seconds never triggers it. Each call therefore also has a maximum total duration, covering every attempt and the waits between them; when it is reached, the call is abandoned. Keeping the read timeout alone was the alternative: it is the usual setting, and the one that lets a slow response hold a request indefinitely. Test: a fake service that sends one byte per second is abandoned at the deadline.

   **Default values in one place.** One helper creates the client of a service with default values for the connect timeout, the read timeout, the total deadline, the number of attempts and the number of simultaneous calls (for example 5 seconds, 10 seconds, 30 seconds, 3 and 10). A new service sets only what differs: an ordinary service sets nothing, and a language model overrides the durations. The protection exists by default, and adding a service does not mean choosing five numbers.
4. **Bounded retries, only when they make sense.** A few attempts (for example 3), exponential backoff with jitter so clients do not retry at the same second. Only on transient errors: network failure, `429`, `502`, `503`, `504`; never on `400` or `401`, which fail identically. `Retry-After` is respected when the provider sends it, within a maximum. Only for calls that can be replayed harmlessly: reads, or writes carrying an idempotency key (same principle as ADR-0052). Never inside a database transaction (ADR-0009). During a request from a person, the total deadline of an ordinary call stays short (a few seconds); work that must insist for long moves to a background task (ADR-0052), which has its own retries. The exception is a call that is long by nature, such as a language model: it is either streamed to the person under the streaming rules of ADR-0009, or run as a background task, with a deadline suited to it.
5. **A concurrency limit per service** (httpx connection pool size, or a semaphore), so a slow service cannot take all connections. This bounds simultaneous calls in one process. It is not the provider's quota, which usually counts calls per minute across all processes: respecting such a quota is a separate mechanism, added by the project that needs it.
6. **Errors translated at the boundary.** The adapter maps provider errors to the application's own exceptions: *transient* (retry later), *permanent* (no point retrying), *refused* (invalid credentials, quota exceeded). A provider's business answer, such as a declined card, is returned as an outcome instead (ADR-0091). The provider's raw message is never returned to the people using the application, since it can contain internal details.
7. **Observability and secrets.** Each call produces a span through httpx auto-instrumentation (ADR-0050), with the service name and the attempt number. API keys come from configuration and are redacted in logs (ADR-0050 filter).
8. **Tests.** No real network in ordinary tests: business code is tested with the fake adapter. The adapter itself is tested with an httpx mock transport (slow responses, `429` with `Retry-After`, `503` then success). The real provider, optionally per project, is checked by a command against its sandbox, on the model of `storage:check` (ADR-0057).

**Retry library.**

| Option | Pros | Cons |
| --- | --- | --- |
| **stamina (chosen)** | Written by Hynek Schlawack (author of attrs and structlog) on top of tenacity, with safe defaults: exponential backoff with jitter, bounded attempts and total time; a test mode that disables retries; designed for instrumentation | Less flexible than tenacity; very particular cases need code of their own |
| tenacity | The reference, very flexible | By default it retries **forever** without waiting: every use must be configured correctly, easy for an agent to get wrong |
| Hand-written | No dependency | A correct retry loop is subtler than it looks |

**Not in the foundation.** A circuit breaker (cutting calls to a failing service for a while) is useful at large scale but adds complexity; decided per project.

**Depends on:** ADR-0009, ADR-0020, ADR-0041, ADR-0050, ADR-0052, ADR-0055, ADR-0057, ADR-0080, ADR-0091.

## Sources

- [stamina](https://stamina.hynek.me/)
- [stamina, motivation](https://stamina.hynek.me/en/23.3.0/motivation.html)
- [stamina on GitHub](https://github.com/hynek/stamina)
- [tenacity guide](https://www.danilchenko.dev/posts/python-tenacity/)
