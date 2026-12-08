# ADR-0075: Production migrations

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Backend

*Reviewed by two second opinions and a final arbitration, which this record follows.*

**The problem.** In production, old and new code run at the same time during a deployment; an `ALTER TABLE` waiting for a lock makes every following query wait behind it; a large data update in one transaction blocks for long and can fail late; and a migration can fail halfway.

**Policy.**

1. **Zero downtime by default.** Additive changes (new table, new optional column, new index) are free. A short, announced maintenance window is a legitimate explicit exception, and still requires a controlled migration.
2. **A destructive migration never ships in the same release as the code that stops using what it removes.** Removal waits for the following release. SQLAlchemy names every mapped column in its `SELECT`s: adding a column is harmless, removing one breaks any code still mapping it.
3. **Renaming is not done in the database.** Keep `title` in the schema and expose it as `name` in the model (`mapped_column("title")`). The real expand-and-contract sequence is reserved for changes of type or structure.
4. **Timeouts in every revision:** a short `lock_timeout` (it bounds the wait for a lock, not how long the lock is held) and a `statement_timeout` suited to the operation. A revision stopped by a timeout is retried by the deployment step, which runs the migration command again a limited number of times; Alembic itself does not retry, and revisions are written to be replayable. One sensitive operation per revision, since locks accumulate until commit. Alembic runs with `transaction_per_migration`, so pending revisions do not share one transaction.
5. **`CONCURRENTLY` operations in a dedicated, replayable revision.** `CREATE INDEX CONCURRENTLY` lets writes continue but adds load and can wait for some transactions; it runs outside a transaction (`autocommit_block()`, which commits what precedes it), so a failure can leave a partially applied revision or an invalid index. The revision therefore starts with `DROP INDEX CONCURRENTLY IF EXISTS`, which makes a rerun clean without a manual procedure.
6. **Data outside migrations.** Backfills run as a batch task (ADR-0052) or an operations command (ADR-0074): one commit per batch, idempotent, resumable. This also keeps migrations pure SQL, so they can be generated and linted.
7. **Every revision can be reversed; production does not do it by default.** Each revision has a working downgrade, and CI upgrades, downgrades and upgrades again, so going back is possible the day it is needed. This is a safety net, not the plan: rolling back the code stays possible thanks to rule 2, fixes go forward in a new migration, and a downgrade on production is a maintainer's deliberate act. It restores the structure, not data a migration removed (rule 10). One exception: the queue library ships no way back for its schema updates (ADR-0053); those revisions say so and refuse to downgrade.
8. **One migration runner per database:** a serialized deployment step, run before the new code is deployed; if it fails, the deployment stops and the old code keeps running.
9. **CI.** Squawk (a PostgreSQL migration linter) analyzes the SQL generated with `alembic upgrade --sql`, and flags risky operations (index without `CONCURRENTLY`, constraint validated at once on an existing table, direct rename…); justified local exceptions are allowed, for example a plain index on a brand-new, unused table. One job runs the tests of the code on `main` against the schema of the pull request: it checks that the deployed code still works after the migration, for expansions and contractions alike.
10. **Before a risky migration:** a restore point available, and a restore procedure already tested once. The job of rule 9 tests the code on `main`, and production may be older than `main`: a risky migration is also checked against the version actually deployed.

**Constraints: one recipe per kind.**

| Constraint | Approach |
| --- | --- |
| Foreign key or `CHECK` | Add as `NOT VALID`, then `VALIDATE CONSTRAINT` separately |
| `NOT NULL` | Add as `NOT VALID`, then `VALIDATE CONSTRAINT` separately (PostgreSQL 18, the minimum of ADR-0007) |
| `UNIQUE` or primary key | Build a unique index `CONCURRENTLY`, then attach it to the constraint |

`NOT VALID` already enforces the constraint on new writes: the code still deployed must respect it.

**Expand and contract, when it is needed** (change of type or structure):

| Step | Behavior |
| --- | --- |
| Add the new column | Optional, with a `server_default` if it will be required (a Python-side `default=` does not protect inserts from the old code); the old column stays the reference |
| Deploy double writing | Read the old column; write both in the same transaction |
| Wait for old writers to disappear | Web instances, workers, tasks and commands |
| Make the old column optional | If it is `NOT NULL`, before the code stops writing to it, or inserts fail |
| Copy and check | Fix every row where the new column differs from the old, not only empty ones: a row written by new code then changed by old code has a filled but wrong value; by batches, without overwriting a concurrent change |
| Switch reads | Read the new column; keep double writing while a rollback of the code remains possible |
| Contract | Stop using the old column, then remove it in a later release |

Removal depends on a verified state, not on a release number.

**The one judgment call, per change.** A real expand-and-contract costs four to five releases. For a destructive change, choose an **announced maintenance** (stop, migrate, restart) when a few minutes of downtime cost nothing (no availability commitment, few people using it, a quiet hour available), and **expand and contract** when downtime has a real cost or the table is large enough for the migration to last. As long as a project has no regular audience, maintenance will almost always be the right choice.

**Which migrations are tested with old data.** A migration can succeed on an empty database and fail, or damage rows, on a real one. A test that fills the previous schema with representative rows, upgrades and checks the result is required in these cases, and only these:

| Change | Test with old data |
| --- | --- |
| Backfill (a batch task or command that updates existing rows, rule 6) | Required: the old rows end up right, and running it twice is safe |
| New constraint on an existing table (unique, `NOT NULL`, foreign key, check), or a change of a column's type | Required |
| Anything else, such as a new table or an optional column | Not required |

Review checks this; no tool does. GitLab requires tests for data migrations and leaves the others optional; the second line is this project's addition, because those changes fail only on existing rows.

**Depends on:** ADR-0007, ADR-0008, ADR-0011, ADR-0031, ADR-0052, ADR-0072, ADR-0074.

## Sources

- [PostgreSQL, client connection defaults (lock\_timeout, statement\_timeout)](https://www.postgresql.org/docs/current/runtime-config-client.html)
- [PostgreSQL, CREATE INDEX CONCURRENTLY](https://www.postgresql.org/docs/current/sql-createindex.html)
- [PostgreSQL, ALTER TABLE](https://www.postgresql.org/docs/current/sql-altertable.html)
- [Alembic, runtime (autocommit\_block, transaction\_per\_migration)](https://alembic.sqlalchemy.org/en/latest/api/runtime.html)
- [Squawk](https://squawkhq.com/)
- [GitLab, testing migrations](https://docs.gitlab.com/development/testing_guide/testing_migrations_guide/)
