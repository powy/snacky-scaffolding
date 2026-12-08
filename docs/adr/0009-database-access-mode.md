# ADR-0009: Database access mode: async end to end

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Backend

| Option | Pros | Cons |
| --- | --- | --- |
| **Async end to end (chosen)** | Many slow external calls and streamed responses handled concurrently by one worker; consistent with FastAPI's async model | Implicit loading forbidden (MissingGreenlet errors); async test fixtures; one forgotten blocking call stalls every request on that worker |
| Sync (plain `def` endpoints run in a thread pool) | Simpler to write, debug and test; the official full-stack FastAPI template uses it (SQLModel with psycopg), so it is not a dated choice | Concurrency capped by AnyIO's thread pool, 40 threads by default: beyond that, `def` endpoints queue; a long external call holds a thread for its whole duration |
| Sync database, async only for external calls | Simplicity where most code lives | Two mental models in one codebase; boundary easy to get wrong |

**Justification.** The decision comes from the projects this foundation is expected to start, not from FastAPI. Several are expected to be dominated by long external I/O: language-model calls lasting several seconds, server-sent event streaming, third-party APIs. The "streaming or long external calls likely" criterion is therefore met from the start; for pure CRUD the conclusion would be the reverse, and sync would be the simpler choice. The cost of async is accepted together with the guardrails below, which are part of the decision.

**Contract.**

- **No external I/O inside an open transaction.** This is the most important rule here: a 20-second model call that keeps a pooled connection drains the pool after a few requests. Transactions are opened, used and committed around database work only; network calls happen before or after.
- **`expire_on_commit=False`** on the `async_sessionmaker`. Without it, reading an attribute after `commit()` triggers an implicit reload and a MissingGreenlet error; this is the first trap, before relationships.
- **`lazy="raise"` on every relationship**, as a project rule in both modes: relationships are loaded explicitly (`selectinload`). `AsyncAttrs` and `awaitable_attrs` are the documented escape hatch when an eager load is impractical.
- **Transactions exist only inside an explicit unit-of-work block**, and the block commits before the response is sent. The section "Where transactions open and commit" below gives the options and the rules.
- **One `AsyncSession` per unit of work**, never shared between concurrent tasks; background tasks open their own; transactions stay short.
- **Explicit pool settings**: `pool_size`, `max_overflow` and above all `pool_timeout`. In async, many requests can wait for a connection at once; without a timeout, saturation shows up as mysterious latency instead of errors.
- **Blocking work kept off the event loop, by kind.** Synchronous I/O (a sync library, file access) goes to a thread (`run_in_threadpool`). Native code that releases the GIL may also run in a thread. Substantial pure-Python computation does not: under CPython's GIL a thread gives no parallelism and can still degrade responsiveness, so it goes to a separate process or a background worker. Password hashing is a specific case with its own concurrency budget (ADR-0019).

**Where transactions open and commit.** Two defaults of the tools break the rules above without any visible line of code.

- *The commit can come after the reply.* The usual FastAPI pattern is a `yield` dependency that opens the session before the route and commits after it. Since FastAPI 0.118, the part after `yield` runs once the response has been sent. A commit that fails then leaves a client that read "201 Created" for a row that does not exist, and no status can show it, since nothing was stored.
- *A read opens a transaction.* SQLAlchemy begins a transaction at the first query and keeps it until a commit or a close. Every signed-in request starts with queries (the session, the membership), so a route that then calls an external service would already hold a transaction, and a pooled connection, during the call.

| Option | Pros | Cons |
| --- | --- | --- |
| **Explicit unit-of-work block (chosen).** A route, a task or a command writes `async with unit_of_work(...) as session:` around its database work; the block commits when it ends, or rolls back on an error; no session exists outside a block | The commit comes before the reply by construction; a transaction is visible in the code; a route that calls an external service reads, closes, calls, then opens a second block; one helper for routes, tasks and commands; independent of how a FastAPI version orders dependency exit | One visible line per route; a request has one short transaction for the check at the edge and one for the work |
| One transaction per request, from a dependency that commits before the reply (`Depends(..., scope="function")`, FastAPI 0.121 or later) | Nothing to write in routes; one transaction per request | The transaction is open before the route starts: a route that calls an external service must remember to close it by hand, so the most important rule of this decision stays one forgotten line away; relies on a recent framework feature |
| Default `yield` dependency | What most tutorials show | The commit comes after the reply: an apparent success for a failed write (ADR-0072) |

Rules of the chosen option:

- **The check at the edge.** The dependencies that authenticate the request and resolve the organization (ADR-0054) run in their own short block, closed before the route starts, and return immutable values. Every route is therefore refused early for a non-member, whether or not it uses the database afterward.
- **The check when the operation happens.** Opening a block for a signed-in request checks again, in the same transaction as the work, that the session is still valid and the membership still exists (ADR-0047: permissions and states are checked when the operation happens, every time, in the same transaction). The route cannot skip it, since the block is the only way to obtain a session. A failed check gives the same answer as at the edge.
- **The check holds until the commit.** By default a transaction guarantees "all or nothing" for its writes; it does not stop another request from changing a row that was only read. The block therefore reads the membership row with a shared lock (`SELECT … FOR SHARE`): removing or demoting that member waits until the block commits, while other requests of the same member run in parallel. Blocks contain no external call, so the wait is a few milliseconds.
- **A request that calls an external service** uses two blocks: read, close, call, then write. The second block checks again like any other.
- **Cost, and the principle behind it: safe by default, faster when a measurement asks for it.** An ordinary request runs two short transactions and repeats two lookups by key. The shared lock is stored in the row, so it is a small write: a request that only reads then waits for the disk at commit, which a pure read does not. This is accepted for every request.
- **Optimization kept in reserve.** If the lock is measured as a bottleneck, a read-only form of the block is added: it checks the membership without locking, and opens the transaction in PostgreSQL's read-only mode, so a write inside it fails instead of passing unprotected. It is not built until a measurement justifies it.
- **Other rows.** The lock covers the membership. A business row changed by another request is covered by the condition inside the write and by constraints (ADR-0067, ADR-0069); rules that span several rows, such as the last owner of an organization, take their own lock, on the organization's row and before the membership check (ADR-0069, rule 3; C11).
- **Considered and rejected:** a lock held in memory (advisory lock), which costs no write but only works if every piece of code that changes a membership takes it too; serializable isolation everywhere, which needs an automatic retry around every block and cancels more transactions under load.
- **Considered and rejected:** doing the check only at the edge, in a transaction separate from the work, and repeating it only in routes judged sensitive. A check that depends on someone judging the route sensitive is a check that gets forgotten, and ADR-0047 already asks for it every time.
- **Proof.** Four tests are written with the helper, before any feature: a commit that fails gives the client an error; no transaction is open during a simulated external call in a signed-in request (read from the transaction span of ADR-0050); a member removed between two blocks is refused by the second; a removal started while a block is open waits, and the block's write succeeds.

**Discussion.**

- **What a blocking call actually stalls.** The event loop of one worker, not the whole process tree: with several uvicorn processes, only the requests on that process freeze (one runs per container, ADR-0087). That is still every request it is serving.
- **Detecting blocking.** Ruff's `ASYNC` rules (from flake8-async) flag common blocking calls at lint time. In development, asyncio's debug mode (`PYTHONASYNCIODEBUG=1`) reports slow callbacks; it is the cheapest blocking detector available.
- **Scope of the no-mixing rule.** It applies to the request path. A separate sync engine for Alembic, CLI scripts or demo seed data is acceptable, since the ORM models are the same; alternatively `alembic init -t async` provides an async `env.py`.
- **Tests.** `httpx.AsyncClient` with `ASGITransport` calls the app in process; each test gets its own database cloned from a template (ADR-0031). The pytest-asyncio `loop_scope` is fixed explicitly (or the AnyIO plugin is used), because mismatched scopes between fixtures and event loops are the main source of async tests failing in confusing ways.
- **Driver.** psycopg 3 serves async code and sync tools alike (ADR-0010). asyncpg's prepared statements have been a recurring source of trouble behind transaction-mode poolers in managed Postgres offerings, a real argument for a foundation that will run on varied hosts.
- **Reversibility.** The service layer (ADR-0003) hides sessions behind functions, but sessions, services, fixtures and some libraries would still change: switching to sync later is a real refactor, not a mechanical one.
- **Validation.** A reference CRUD journey with relationships, commit, rollback and simulated slow external calls, with its tests, checks event-loop blocking and pool saturation under concurrency. It is not skipped: this journey and its tests demonstrate the approach better than the choice itself. psycopg's async mode needs a selector event loop on Windows, checked there.
- **Streaming responses.** No streaming example ships in the foundation: it is a product feature. A project that streams (a language-model answer, the progress of a long operation) follows these rules. Server-sent events (SSE) are the recommended format, read on the frontend with `fetch` so a POST can carry the usual headers; no library is fixed. Permissions and organization membership are checked before the first byte is sent. No transaction stays open while the stream emits; the result is saved at the end in a short transaction. Work in progress is canceled when the client disconnects. A periodic heartbeat keeps the connection alive, and proxy buffering is disabled for the response. Work that can last more than a few minutes runs as a task (ADR-0052), and the stream only relays its progress.

**Depends on:** ADR-0006, ADR-0008, ADR-0010.

## Sources

- [SQLAlchemy session basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)
