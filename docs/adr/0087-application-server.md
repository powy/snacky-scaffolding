# ADR-0087: Application server: uvicorn, started from the application's own entry point

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Backend

**What is decided.** FastAPI does not accept connections itself: an ASGI server listens on a port and hands each request to it. ADR-0009 and ADR-0080 assumed uvicorn without the choice ever being made. Any ASGI server runs the same application code, so the choice is cheap to change; what makes it matter is ADR-0080's shutdown order. On `SIGTERM`, the application's own code must act first (readiness fails, draining delay) and only then tell the server to stop, with one server process per container.

| Option | Pros | Cons |
| --- | --- | --- |
| **uvicorn, started from the application's own entry point (chosen)** | FastAPI's default: `fastapi dev` and `fastapi run` use it, so development and production run the same server; the most used and documented, assumed by examples and agents; proxy headers and a graceful shutdown timeout; one process per container is its normal mode | No public way to take over the stop signal: the application subclasses its `Server` and replaces the internal method that installs its signal handlers (vLLM does the same). That method has changed between versions, so an upgrade can break ADR-0080 silently unless a test catches it |
| Hypercorn | A documented way to control shutdown (`serve(..., shutdown_trigger=...)`), which fits ADR-0080's order exactly; HTTP/2 and HTTP/3 | Much less used; before version 1.0 (0.18.0, November 2025); essentially one maintainer; slower than uvicorn; development would still run uvicorn through `fastapi dev`, so two servers in the stack |
| Granian | Written in Rust, fastest in benchmarks; HTTP/2; actively maintained | Starts a parent process managing its workers, which conflicts with ADR-0080's handler; no stable API confirmed for embedding it and controlling shutdown; its speed does not matter here, where the database and password hashing are the bottlenecks |
| Gunicorn with uvicorn workers, or its own ASGI worker | Mature process manager that restarts dead workers | A parent process always receives the signal, which contradicts ADR-0080; the ecosystem is leaving this model (uvicorn 0.30 moved its Gunicorn worker to a separate package and added its own multi-process mode; FastAPI's image built on it is deprecated); restarting processes is the host's job (ADR-0040) |

**Justification.** Behind the HTTPS proxy of ADR-0082, HTTP/2 to the application brings nothing, and every option supports proxy headers and streaming responses. What decides is ADR-0080's shutdown order against how common the server is. Hypercorn fits ADR-0080 best on paper, but puts a rarely used, pre-1.0 server in production and a different one in development: the split between environments that ADR-0086 rules out for containers. uvicorn needs one small class touching an internal method; the risk is contained because versions are pinned exactly (ADR-0035), upgrades arrive as pull requests (ADR-0038), and the shutdown test of ADR-0080 fails in CI if an upgrade breaks the override.

**Rules.**

1. **Entry points.** Production starts uvicorn from the application's own module (for example `python -m app.serve`), not from `fastapi run` or the `uvicorn` command, which cannot install the application's signal handler. Development uses `fastapi dev` (ADR-0035), so both run uvicorn.
2. **Shutdown.** One small subclass of uvicorn's `Server` replaces its signal handling with the handler of ADR-0080. It is the only place that touches uvicorn's internals, and it says so in a comment citing ADR-0080.
3. **Guard.** The shutdown test of ADR-0080 (`/readyz` fails before connections are refused, requests in progress finish) is the gate for every uvicorn upgrade.
4. **Settings in code.** Proxy headers trusted only from configured addresses; the graceful shutdown timeout of ADR-0080; a keep-alive timeout shorter than the proxy's, so the proxy never reuses a connection the server is closing.
5. **One process per container.** No `--workers` and no Gunicorn; more capacity means more containers (ADR-0080, ADR-0010).
6. **What would change this decision.** If uvicorn makes the override impossible, the entry module switches to Hypercorn and its `shutdown_trigger`; the application code does not change.

**Proof.** At build time, the exact method to override is checked against the pinned uvicorn version, and the shutdown test of ADR-0080 passes against the production entry point.

**Depends on:** ADR-0006, ADR-0009, ADR-0010, ADR-0035, ADR-0038, ADR-0040, ADR-0080, ADR-0082, ADR-0086.

## Sources

- [uvicorn, discussion on programmatic shutdown](https://github.com/encode/uvicorn/discussions/1103)
- [uvicorn, signals re-raised after shutdown (issue 2289)](https://github.com/encode/uvicorn/issues/2289)
- [vLLM launcher, uvicorn signal capture overridden](https://docs.vllm.ai/en/latest/api/vllm/entrypoints/launcher/)
- [Hypercorn, API usage (shutdown\_trigger)](https://hypercorn.readthedocs.io/en/latest/how_to_guides/api_usage.html)
- [Granian](https://github.com/emmett-framework/granian)
- [uvicorn 0.30.0 release notes](https://marcelotryle.pages.dev/blog/2024/05/28/uvicorn-0300-release)
- [uvicorn-worker](https://pypi.org/project/uvicorn-worker)
- [FastAPI, server workers](https://fastapi.tiangolo.com/deployment/server-workers/)
