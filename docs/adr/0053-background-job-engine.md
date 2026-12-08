# ADR-0053: Background job engine: Procrastinate

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Background work

**Criteria**, derived from earlier decisions:

- **No extra infrastructure.** PostgreSQL is the only service (ADR-0007); adding Redis or RabbitMQ means one more service in development, CI and production.
- **Native async** (ADR-0009).
- **Enqueue atomic with the business write** (ADR-0052). An engine storing tasks in PostgreSQL can do this with no extra part, provided it writes the task on the connection of the business transaction: a second connection to the same database is a second transaction. An engine using an external broker needs an outbox table and a relay process to do it.
- **The contract of ADR-0052**: recovery of abandoned tasks, bounded retries, locks, scheduling, visibility.
- **Maturity and maintenance**, since several projects will depend on it.

| Option | Extra infrastructure | Async | Enqueue in the business transaction | Retries, abandoned tasks, scheduling | Maturity and limits |
| --- | --- | --- | --- | --- | --- |
| **Procrastinate** | None (PostgreSQL 13+) | Yes, the recommended mode; sync also supported | Yes, when the job row is written on the connection of the business transaction, which Procrastinate supports for a connection supplied by the application (see *Enqueue in the business transaction* below) | Per-task retry strategies and manual retry; documented recovery of stalled jobs; locks and queueing locks; periodic tasks | Mature, Django integration, uses psycopg (same driver as ADR-0010). The project states it is looking for more maintainers: a continuity risk |
| **PgQueuer** | None (PostgreSQL 12+) | Yes (examples with asyncpg) | Yes, stated explicitly | Retries with backoff; cron-like schedules; per-entrypoint concurrency limits; recovery of stalled jobs not documented | Younger; one main maintainer; terminal dashboard and Prometheus metrics; asyncpg-based while ADR-0010 uses psycopg |
| **DBOS Transact** | None (PostgreSQL) | Yes | Yes | Durable workflows: each step is checkpointed and a workflow resumes from its last completed step after a crash; queues with concurrency limits, rate limits, deduplication and priorities; cron schedules | MIT license, backed by a company; a different programming model (workflows and steps); throughput bounded by PostgreSQL |
| Home-made queue (`FOR UPDATE SKIP LOCKED`) | None | Yes | Yes | Everything to write and test: recovery, retries, locks, scheduling | Full control; the whole contract is our code and our bugs |
| Taskiq | Redis, RabbitMQ or NATS | Native | No | Scheduler included; retries through middleware | Closest replacement for arq; a broker to run |
| Celery | Redis, RabbitMQ and others | Sync-first; async needs workarounds | No | Most complete retry machinery; acknowledges before execution by default, which must be changed to avoid losing tasks | Most mature, large ecosystem, Flower for monitoring; heavy |
| Dramatiq | Redis or RabbitMQ | Sync actors | No | Retries with backoff by default; periodic tasks need an external scheduler | LGPL-3.0 license |
| arq | Redis | Native | No | — | In maintenance-only mode; not for a new project |
| RQ, Huey | Redis (Huey: also SQLite) | No | No | Retries and scheduling | Sync; Huey is not designed for large worker fleets |
| Temporal | A Temporal server (cloud or self-hosted) | Native | No | Per-activity retries; persisted workflow progress | Most powerful; requires deterministic workflow code; a bigger problem than a task queue |

**Why broker-based engines are not the default here.** Celery or Taskiq with Redis or RabbitMQ are the common choice in many applications, and they are not ruled out by ADR-0052; they cost more to use correctly. The issue is the *dual write*: registering an account writes to PostgreSQL, and enqueueing the verification email writes to the broker, and no transaction covers both.

| Order | What can go wrong |
| --- | --- |
| Send the task to the broker, then commit | The transaction fails (constraint violation, crash) but the task is already queued: an email is sent for an account that does not exist. Or the worker runs before the commit is visible, does not find the account, and fails |
| Commit, then send the task (the usual `on_commit` hook) | The process crashes in between, or the broker is briefly unreachable: the account exists, but the email is never sent, and nobody knows |

The second case is rare, and many applications accept it, knowingly or not, which is partly why broker setups appear to work well. The standard fix is the **outbox pattern**: the business transaction writes a row in an `outbox` table (atomic), a relay process reads it and pushes tasks to the broker, and the broker's workers run them. It works with any broker, but there are then three parts to run and test (table, relay, broker) instead of one, and a PostgreSQL queue exists anyway, as the outbox.

Queues stored in the database are not unusual: Rails 8 made Solid Queue, a database-backed queue, its default job backend; Oban, on PostgreSQL, is the standard job library in Elixir; River (Go) and pg-boss (Node) follow the same model. Brokers dominate largely for historical reasons (Celery dates from 2009) and in very high-throughput systems.

|  | Queue in PostgreSQL (Procrastinate, DBOS…) | Broker (Celery, Taskiq…) + outbox |
| --- | --- | --- |
| Services to run | PostgreSQL only | PostgreSQL, plus Redis or RabbitMQ, plus the relay |
| Atomicity with business data | On the same connection, with no extra part | Through the outbox: more code |
| Throughput | Ample up to thousands of jobs per second; the database becomes the limit beyond | Much higher; built for very large volumes |
| Ecosystem and tooling | Smaller | Very rich (Celery: Flower, integrations everywhere) |
| Durability of the queue | PostgreSQL's (backed up, replicated) | The broker's: Redis can lose data on a crash depending on its persistence settings; RabbitMQ is safer |

For a foundation that starts small projects, the PostgreSQL queue wins: fewer parts, and atomicity without an outbox or a relay. A project that outgrows PostgreSQL's throughput can move to a broker and add the outbox; if tasks are enqueued through an interface that does not know the engine, the change stays local.

**Analysis.** Among broker-free engines, arq is in maintenance and Temporal is out of proportion. Three serious options remain, with two different models:

- **Procrastinate, a classic task queue.** Closest to the contract of ADR-0052 (retries, locks, stalled jobs, periodic tasks) and on the same driver as ADR-0010. Its risk is maintenance continuity.
- **DBOS Transact, durable workflows.** The strongest answer to "crash after the external effect": a step whose result has been saved (a model call, a sent email) is not redone, which suits long multi-step tasks. Its cost is a programming model to adopt and dependence on a company-backed project.
- **A home-made queue**, as a fallback if neither fits, at the price of writing and testing the whole contract.

**The two models on one example.** A task summarizes a document: read it, call a language model (30 seconds, a few cents), store the summary and send an email. The worker crashes right after the model call.

|  | **Procrastinate**: classic task queue | **DBOS Transact**: durable workflows |
| --- | --- | --- |
| What a task is | A function; it succeeds or is replayed **whole** | A function split into **steps**; the result of each completed step is saved in the database |
| After the crash | Everything restarts: the model is called again (time, cost, and possibly a different answer) | The workflow is replayed, but the model step returns its saved result without calling the model; only the last step runs |
| Crash after the provider accepted the call, before the result is saved | The call is repeated | The call is repeated: no engine can know that it was accepted |
| To avoid the repeated call | By hand: split into chained tasks (A calls the model and saves the result, then enqueues B) | Automatic |

**Procrastinate.** The simplest model: one function is one task, understood at once by an agent or a new developer. Covers natively most of the ADR-0052 contract (retries, locks, periodic tasks); async is the recommended mode; uses psycopg, the driver of ADR-0010; MIT license; Django integration; still released actively (3.10.0 in September 2026). Its README states it is looking for additional maintainers: a continuity risk, not an abandonment. Expensive multi-step tasks must be split by hand.

**DBOS Transact.** Answers directly the crash after an expensive effect, frequent in the expected projects (ADR-0009 was justified by long model calls). Queues with concurrency and rate limits, deduplication, priorities, scheduling; workflow state is SQL rows that can be queried to inspect and recover. MIT license, company-backed, released very actively (3.4.0 in October 2026). It brings a programming model with one strict rule: the workflow's control flow must be **deterministic**. Replayed with the same inputs and the same saved step results, it must call the same steps in the same order. This does not exclude non-deterministic work such as model calls: that is precisely what goes inside steps, whose results are recorded and returned on replay. What must stay out of the workflow body is anything that changes between runs outside a step (random values, current time, direct I/O). It is one more rule for agents to follow, and a determinism mistake is subtle to debug. Its arguments come mostly from its own publications.

**Chosen: Procrastinate, behind a small interface of our own** (`enqueue(session, task, arguments)`, task declaration), with one written convention: **an expensive multi-step task is split into chained tasks, each saving its result** before enqueueing the next, so a crash never redoes a step whose result has been saved. A crash between the provider's acceptance and the saving of the result still repeats the call, in this model as in any other (ADR-0052); the provider's idempotency key covers that case, for as long as the provider remembers it (for example 24 hours at Resend). A retry after that time, such as a manual one (ADR-0074), may produce the effect twice. The model is simple enough for agents to apply without a determinism trap, it shares the driver of the rest of the stack, and the project still releases regularly. The maintenance risk is contained by the interface and the MIT license: the code can be taken over or the engine replaced.

**Enqueue in the business transaction.** ADR-0052 requires that a task and the business change it belongs to are saved together or not at all. Storing the queue in the same database is not enough: the task row must be written on the same connection as the business change, inside its transaction. A connector with its own pool writes on another connection, so the task could be saved while the business change is rolled back, or the reverse.

| Option | Pros | Cons |
| --- | --- | --- |
| **The job is written on the session's own connection (chosen)**: Procrastinate accepts a connection supplied by the application, and the adapter passes it the driver connection of the current SQLAlchemy session | The guarantee of ADR-0052 with no extra table and no extra process; a feature documented by Procrastinate | Procrastinate's documented SQLAlchemy example is synchronous: the async path must be proven on the pinned versions; the adapter depends on psycopg, as the rest of the stack does (ADR-0010) |
| An outbox table of our own, written in the business transaction, and a relay task that moves its rows into the queue (fallback) | Depends on no feature of the engine; works with any engine | One more table and one more task to write and test; a short delay before a task starts |
| Enqueue right after the commit | Simplest | The task is lost if the process stops between the commit and the enqueue. Rejected by ADR-0052 |

Rules of the interface:

- **`enqueue` requires the caller's session.** There is no way to enqueue without one. Enqueueing after the commit, through the queue's own connection, would look correct and silently lose the guarantee; a mandatory argument turns that mistake into a type error (ADR-0014).
- **The adapter never commits, rolls back or closes the connection it receives.** The caller owns the transaction (ADR-0072).
- **A failed enqueue fails the whole operation.** In PostgreSQL a failed statement makes its transaction unusable, and a business change whose task cannot be queued must not be saved.
- **"Already queued" is not a failure.** A task refused because the same one is already pending (the queueing key of ADR-0052) is a normal outcome. The insert runs inside a savepoint, so this refusal leaves the business transaction usable.
- **Workers are notified at commit**, not when `enqueue` is called.

**Proof.** This is the first acceptance test of the task mechanism, written before any feature uses it, against the real connector and not the in-memory one used by ordinary tests: a business transaction that rolls back leaves no job; one that commits leaves exactly one; another connection sees neither the business row nor the job before the commit. A Procrastinate update must pass this test.

**If the proof fails**, the outbox table and its relay are built instead. The contract of ADR-0052 and the `enqueue` interface stay the same, so no caller changes.

**The queue's tables are created by Alembic.** Procrastinate needs its own tables and ships them as plain SQL files, with its own command to apply them; it leaves the tracking of what was applied to the project. Alembic (ADR-0011) takes that role.

| Option | Pros | Cons |
| --- | --- | --- |
| **Frozen SQL files run by Alembic migrations (chosen).** Procrastinate's SQL is copied unchanged into a `.sql` file committed next to the migration that executes it; the migration records the library version and the original file name. The first file is the complete schema of the pinned version; later ones are the library's incremental scripts | The migration history alone rebuilds an identical database, at any point of its history, whatever library version is installed; one command for development, tests (ADR-0031), CI and production; the SQL stays identical to the original, so it can be compared with it | Manual work when a Procrastinate release contains SQL: copy the files and write the migration |
| Two systems side by side: Alembic for the application's tables, Procrastinate's command for its own | Nothing to copy | Workable with one script that orders the two steps everywhere, but the history of the database is then split between the repository and the installed library, and the start-up check (ADR-0080) does not cover the queue |
| An Alembic migration that reads the SQL from the installed library | Nothing to copy; one command | The same migration gives a different result depending on the installed version, so two databases with the same history can differ |

- **Autogeneration.** The queue's tables are in the database but not in the application's models, so Alembic's autogeneration would propose to drop them and `alembic check` would fail. They are excluded by name in `env.py`, and only they: a dropped application table is still detected. A test covers the exclusion.
- **Upgrades.** Every Procrastinate upgrade is reviewed by a person and never merged automatically (ADR-0038); a migration is added only when the release contains SQL. The order of operations is decided below.
- **Tests.** The proof above runs on a database built by Alembic alone, and ends by running the task with a real worker: it also proves the queue's schema. A second test lists the SQL scripts of the installed library and fails if one is not recorded in the repository, which catches a library upgraded without its migration (how the library lays out its scripts is confirmed at build time).
- **Linting.** These files are left out of what Squawk checks (ADR-0075): the SQL is not the project's to rewrite. This is a scope of the check, not an exception that would need an expiry date (ADR-0078).

**Upgrading Procrastinate: the order of operations.** During a deployment, old and new code run side by side. Procrastinate marks each of its SQL scripts for that: a `pre` script runs before the new library version is deployed, and the old code still works with it; a `post` script runs only once the new version runs everywhere, because the old code would break with it. ADR-0075 runs every migration before the new code (rule 8), so a `post` script shipped in the same release as the library would run while the old library is still live.

| Option | Pros | Cons |
| --- | --- | --- |
| **Two releases (chosen as the default).** The first contains the new library version and its `pre` scripts; a later one contains the `post` scripts | No interruption; no new deployment step; it is rule 2 of ADR-0075 applied to the queue, since a `post` script is a removal that waits one release | The upgrade is spread over two releases |
| **Stop, migrate, restart (permitted exception).** Stop the API and the workers, run every script, deploy, restart; Procrastinate documents it as the simple path | The simplest and the hardest to get wrong; one release | The application is unavailable for about a minute; the API stops too, since it creates tasks |
| A second migration step after the deployment | One release, no interruption | A step added to every deployment for a case met a few times a year; a failure there happens with the new code already live; Alembic has no notion of "after" migrations, so it would have to be built |

The sequence of the default:

1. Read the release notes of the new version and list its SQL scripts. With no script, the upgrade is an ordinary dependency update, in one release.
2. Release 1: raise the library version; copy the `pre` scripts as frozen files, each run by its own migration. The deployment runs the migrations, then deploys the code, as always.
3. Check that release 1 runs on every API and worker instance.
4. Release 2: copy the `post` scripts as frozen files, each run by its own migration.

Safeguards: a frozen file keeps Procrastinate's original name, which contains `pre` or `post`; a CI check refuses a change that both raises the library version and adds a `post` file, with a message that explains the two releases. A project that accepts a short announced stop uses the exception, which ADR-0075 allows (rule 1), and states it in the pull request. Two points are confirmed at the first upgrade that has a `post` script: how often they occur (rarely, from the release history), and that the new code runs indefinitely without them, as the documentation indicates.

*Reviewed by a second opinion, whose corrections are included: frozen files in place of SQL pasted into the migration, reproducible history as the main reason, the autogeneration exclusion, "only releases that contain SQL", an explicit upgrade sequence, and "stop, migrate, restart" as an option.*

**When to revisit.** A project dominated by long multi-step workflows (agents, chains of model calls) moves to DBOS Transact when hand-written chaining becomes a burden; thanks to the interface, the change stays local. A project whose throughput outgrows PostgreSQL moves to a broker with an outbox (see above).

**Operating a queue in PostgreSQL.** Practices from the literature, applied whatever the engine:

- **Short worker transactions.** A long-open transaction holds back vacuum and degrades the queue; ADR-0009 and ADR-0052 already require it (read, call outside any transaction, record in a short transaction).
- **`FOR UPDATE SKIP LOCKED`** to fetch jobs without contention (Procrastinate does this), and an index suited to the fetch query (pending jobs by scheduled time).
- **Monitoring** of dead tuples and vacuum on the queue tables, so a slow degradation is seen before it becomes an incident.
- **Timeouts** (`idle_in_transaction_session_timeout`, statement timeouts) as a safety net against forgotten transactions.
- **Retention.** Finished jobs are purged after a period, so the table stays small.

At modest scale, a queue in PostgreSQL is widely considered the right call; under very heavy load, lock contention and vacuum pressure are the limits, which is when a broker becomes worth its cost. Links are in the Sources section below.

**Depends on:** ADR-0007, ADR-0009, ADR-0010, ADR-0052.

## Sources

- [Choosing a Python task queue library in 2026](https://aleksul.space/posts/choosing-python-task-queue-library/)
- [Celery alternatives in 2026 (published by one of the compared vendors)](https://encore.dev/articles/celery-alternatives)
- [arq repository (maintenance-only notice)](https://github.com/python-arq/arq)
- [Procrastinate documentation](https://procrastinate.readthedocs.io)
- [Procrastinate: retry stalled jobs](https://procrastinate.readthedocs.io/en/main/howto/production/retry_stalled_jobs.html)
- [PgQueuer repository](https://github.com/janbjorge/PgQueuer)
- [DBOS Transact for Python](https://github.com/dbos-inc/dbos-transact-py)
- [Brandur, Transactionally staged job drains in Postgres](https://brandur.org/job-drain)
- [Brandur, Postgres queues](https://www.brandur.org/postgres-queues)
- [PlanetScale, Keeping a Postgres queue healthy](https://planetscale.com/blog/keeping-a-postgres-queue-healthy)
- [Microsoft, Potential consequences of using Postgres as a job queue](https://techcommunity.microsoft.com/blog/adforpostgresql/potential-consequences-of-using-postgres-as-a-job-queue/4514332)
- [Procrastinate](https://github.com/procrastinate-org/procrastinate)
- [DBOS, Why your workflows should be Postgres rows](https://www.dbos.dev/blog/why-workflows-should-be-postgres-rows)
- [Judoscale, Choosing the right Python task queue](https://judoscale.com/blog/choose-python-task-queue)
