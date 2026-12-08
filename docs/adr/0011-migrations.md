# ADR-0011: Migrations: Alembic

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Backend

| Option | Pros | Cons |
| --- | --- | --- |
| **Alembic (chosen)** | Standard companion of SQLAlchemy; autogenerates migrations from models; versioned history | Autogeneration misses some changes (renames, some constraints) and must be reviewed |
| Versioned SQL files (dbmate, Sqitch) | Explicit, readable SQL; independent of the ORM | Models and schema maintained separately, by hand |
| `create_all()` without migrations | Instant start | Cannot evolve an existing database; unacceptable once real data exists |

**Justification.** Migrations are mandatory from the first commit, so the schema has a complete history from day one. Alembic is the natural choice with SQLAlchemy. The test suite builds its template database by running all migrations (ADR-0031), so every test run also tests them. Because the authentication package ships its own migration branch (ADR-0046), there are several heads: the command is `alembic upgrade heads`, never `upgrade head`, and the dependency between the branches is declared explicitly.

**Discussion.** Migrating an empty database proves the schema can be built, not that existing data migrates correctly. Backfills, new constraints on existing tables and column type changes get a test with representative data (the list is in ADR-0075). CI also checks that models and migrations have not drifted apart (`alembic check`).

**Several series of migrations: the mechanics.** The database holds tables from three origins: the application's series, the authentication package's series (ADR-0046), and the queue's tables, created by application migrations from frozen SQL files (ADR-0053). These points make the choices above work in practice; none has a real alternative.

- **Creating a migration.** With several heads, Alembic refuses to guess where a new revision belongs. `mise run db:revision` names the application's branch (`--head app@head`) and writes into the application's migration folder; it is listed in AGENTS.md, so nobody meets the error.
- **Keeping the series apart.** Autogeneration compares the application's models with the database. Without a filter it proposes to drop the package's tables and the queue's, or writes the package's changes into the application's series. The filter in `env.py` excludes them by name, on both sides of the comparison: tables read from the database and tables present in the models. This matters when the package's models are loaded so that foreign keys to the account resolve: excluding only the database side would make Alembic propose to create the package's tables again.
- **Two tests for the filter.** A migrated, unchanged database produces no operation. A deliberate change to an application model produces exactly the expected operation and touches no package or queue table. The first test alone would also pass with a filter that excludes everything.
- **Finding the package's migrations.** Their location is taken from the installed package, never from a folder path of this repository, so a project that installs the package gets them. ADR-0073's consumer test, which installs the built package in an isolated environment, also proves that the migration files are in the package. This is the package's own versioned history, not a revision of the application that would run whatever SQL a dependency contains (the option rejected in ADR-0053): a published package migration is never modified or removed.

*Reviewed by a second opinion, whose corrections are included: the second filter test, filtering on both sides, and immutable package migrations.*

**Depends on:** ADR-0008, ADR-0046, ADR-0053.
