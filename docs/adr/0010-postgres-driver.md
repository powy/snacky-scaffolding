# ADR-0010: Postgres driver: psycopg 3

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Backend

| Option | Pros | Cons |
| --- | --- | --- |
| **psycopg 3 (chosen)** | Sync and async in the same driver; actively maintained; official successor of psycopg2 | Slightly slower than asyncpg in raw benchmarks |
| asyncpg | Very fast; widely used with async SQLAlchemy | Async only; its own API; known pitfalls with prepared statements behind a transaction-mode pooler (PgBouncer) |
| psycopg2 | Historically the most common | Sync only; maintenance mode; no reason to pick it for a new project |

**Justification.** The convincing benefit of psycopg 3 is one driver for async application code and for sync tools (scripts, test fixtures). Performance is not used as an argument either way without a measurement on a representative workload; asyncpg remains an option if such a benchmark shows a useful gain.

**Discussion.** Points to settle: whether a connection pooler (PgBouncer or the host's built-in pooler) is expected in production, since it affects prepared statements; and whether raw driver speed matters for the expected workload. Both drivers work with SQLAlchemy; switching later is mostly configuration, but transactions, type handling and pooler behavior must be re-tested.

- **Performance in context.** asyncpg's advantage comes from its binary protocol implementation; in an application, query design, indexes and round trips dominate. No ranking is assumed without a measurement on this workload.
- **Connection poolers.** Managed Postgres offers often put a pooler (PgBouncer or equivalent) in transaction mode in front of the database. Since version 1.21, PgBouncer can support protocol-level prepared statements in transaction mode when configured (max\_prepared\_statements). Behavior depends on the versions and settings of PostgreSQL, the driver and the pooler, so they are pinned and tested together rather than assumed.
- **Same driver everywhere.** psycopg 3 also serves scripts, Alembic migrations and test fixtures in sync mode, so one driver covers the whole project; with asyncpg, sync tools need a second driver, although Alembic itself can run with an async configuration.
- **Installation.** psycopg 3 ships a binary package (`psycopg[binary]`) with no system dependency, which keeps Docker images and developer setups simple.
- **Decision criteria.** With async (ADR-0009) and no transaction-mode pooler planned, asyncpg is a valid choice; otherwise psycopg 3 is the simpler default.
- **Operations.** SQLAlchemy owns application connection pooling; no psycopg\_pool is stacked beneath it by accident. Migrations may use a separate direct URL that bypasses the pooler.
- **Connection budget.** A limit per process does not by itself keep the total under PostgreSQL's limit, so the budget is written for the whole deployment.
  - *Per process,* every distinct pool and dedicated connection is counted once: the application pool with its permitted overflow (`pool_size` + `max_overflow`); in the worker, the queue's own pool and its listening connection (ADR-0053). The API enqueues on the session's connection (ADR-0053), so it adds no queue pool; a connection shared by two uses is counted once. Whether the listening connection is inside or outside the queue pool's limit is checked for the connector in use when the worker is built.
  - *In total,* each process's figure is multiplied by the highest number of processes that can run at once, including the overlap of old and new instances during a deployment, and capacity is left for the migration runner and for administration.
  - The budget is documented per project with its hosting (ADR-0040).
- **Validation.** Transactions, JSONB, timezone-aware dates, cancellation, reconnection and migrations are tested through the real connection path, pooler included. `psycopg[binary]` bundles libpq, so its updates are tracked like any other dependency.
- **Prepared statements, in practice.** Disabling statement preparation can be the right setting for a given deployment. With asyncpg, disabling its statement cache does not by itself guarantee that no prepared statement is ever used, so the setting is verified against the real pooler rather than assumed.

**Depends on:** ADR-0009.

## Sources

- [Psycopg: prepared statements and PgBouncer](https://www.psycopg.org/psycopg3/docs/advanced/prepare.html)
- [PgBouncer changelog: prepared statements in transaction pooling, since 1.21](https://www.pgbouncer.org/changelog.html)
