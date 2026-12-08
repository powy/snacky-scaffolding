# ADR-0081: Database roles: an owner role, a limited application role, purges through controlled functions

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Operations

*Reviewed by a second opinion, whose corrections are included: the function enforces the retention itself, the recording date is set by the database, the precautions for the function are part of the decision, indirect deletion through foreign keys is covered, rights are explicit, and tests use the real roles.*

**What is decided.** A role is a PostgreSQL account with a list of what it may do on each table. ADR-0077 and ADR-0079 make the audit log (`audit_events`) and the authentication log (`auth_events`) append-only through such rights, and named three roles without saying who creates them, how rights reach new tables, or which role the tests use. This record decides the roles for the whole database.

| Option | Pros | Cons |
| --- | --- | --- |
| **Two roles and purge functions (chosen).** An owner role runs the migrations and owns every object. The application role, used by the API and the worker, has explicit rights table by table; on the two logs, it can read and insert only. Old log lines are removed by a database function it may call | The application cannot modify a log line, and cannot alter or drop any table; a wrong call to the purge cannot delete recent lines; no third role, password or pool | Two roles to create on every host; rights to grant for each new table; two functions to write with care |
| Three roles: owner, application, purge | The classic separation; the purge can be reserved to a separate process | A third role and password on every host; if the worker holds both passwords, the separation stops accidents only (as ADR-0079 already noted); unless it also goes through a limited function, the purge role can delete any line |
| One role and a trigger that refuses changes to the logs unless the purge announces itself in its transaction | Nothing to create on any host; the lightest start | Any code can announce itself as the purge; the application still owns every table and can drop one by mistake |

**Justification.** The principle applied is the one of ADR-0009: safe by default. An application that cannot alter or drop tables needs a second role in any case; the function then removes the need for a third. The three-role option is not worse in itself: its distinct benefit is a purge reserved to a separate process, which nothing requires today.

**The guarantee, stated precisely.** The application role cannot modify existing log lines, and can delete only eligible lines, through the controlled function. This protects against a bug or an agent using the application's credentials. It is not proof of integrity against an administrator, nor against a compromised application able to insert false events (ADR-0077). A mistake in the function's own SQL remains possible, which is why the function has its own tests.

**The roles.**

- **Owner role.** Runs the migrations and owns every table, sequence and function. It is not a superuser. Its credentials are given to the migration step only (ADR-0075), never to the API or the worker.
- **Application role.** Used by the API and the worker. It owns nothing, cannot create objects in the application's schemas, and cannot switch to the owner role (`SET ROLE`).
- **Creation.** Roles are created outside Alembic: a script run by Docker Compose locally and in CI, and a documented step per host (ADR-0040). Role names come from configuration (ADR-0035); the migrations of the application and of the authentication package read the application role's name from that configuration, so the package grants rights on its tables without knowing a project's names.
- **Hosts.** This works on any host that lets one role own the objects and another use them. A host that forbids it prevents the model; that is checked when a host is chosen (ADR-0040).

**Rights are explicit.**

| Option | Pros | Cons |
| --- | --- | --- |
| **Each migration grants exactly what its objects need (chosen)** | A forgotten grant fails at the first test, which is the safe direction; nothing receives more than it was given | One line per new table |
| Automatic rights on new objects (`ALTER DEFAULT PRIVILEGES`), with exceptions for the logs | Nothing to write per table | Depends on which role really creates the objects and does not change existing ones; a broad grant followed by exceptions can silently give too much |

- Ordinary tables receive the rights the application needs, including on their sequences and functions. The logs receive `SELECT` and `INSERT` only. No general `GRANT ALL`.
- The queue's tables and functions (ADR-0053) receive their rights in the migration that runs their frozen SQL file.
- A test compares the rights really present in the migrated database with the declared ones, in both directions: a missing right and an excessive right both fail.

**Rules for a log table.**

- **No path of deletion or change.** No `UPDATE`, `DELETE` or `TRUNCATE` right; no ownership of the table or its schema; and no foreign key that deletes or modifies a log line when another row changes (`ON DELETE CASCADE`, `ON DELETE SET NULL`, `ON UPDATE CASCADE`). Deleting an account must not erase its events (ADR-0077 already keeps the pseudonymized identifier). A test inspects the database for such foreign keys.
- **The recording date belongs to the database.** Each line has a recording date set by PostgreSQL, which the application can neither supply nor override; a default value alone would not prevent that, so it is enforced by the database. The purge counts from this date. The business date of the event stays a separate field.

**The purge functions.** One function per log, created by a migration of the series that owns the table (the application's for `audit_events`, the package's for `auth_events`).

- Fixed tables and a threshold computed inside PostgreSQL from the recording date. The caller supplies no table name, no condition and no duration; at most a batch size, with an upper limit.
- The function runs with its owner's rights (`SECURITY DEFINER`), with PostgreSQL's documented precautions: owned by the owner role; table names qualified by their schema; a fixed `search_path` that excludes any schema the application can write to, with `pg_temp` last; the execution right removed from `PUBLIC` and granted to the application role only; creation and rights set in the same transaction.
- **The retention period is in the function.** Changing the 12 months, or adding a controlled way to clear the actor of deleted accounts (ADR-0077), is done by a migration that replaces or adds a function, not by configuration.

**Tests use the real roles.** A test-only administrator role, created by the Compose initialization script and never present in production, prepares the test databases (clone and drop, ADR-0031, which needs `CREATEDB`). The owner role applies the migrations, as in production. The application code under test connects with the application role, as in production. The tests check:

- reading and inserting log lines is allowed;
- update, direct delete, `TRUNCATE` and dropping the table are refused;
- the purge removes old lines and keeps recent ones, and the boundary is exact;
- after every migration, the rights are exactly the declared ones.

**Depends on:** ADR-0011, ADR-0031, ADR-0035, ADR-0040, ADR-0053, ADR-0072, ADR-0075, ADR-0077, ADR-0079.
