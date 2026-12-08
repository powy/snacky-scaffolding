# ADR-0007: Database: PostgreSQL

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Backend

| Option | Pros | Cons |
| --- | --- | --- |
| **PostgreSQL (chosen)** | Industry standard; JSONB, rich constraints, partial indexes; template databases for test isolation; offered by every host | A service to run (Docker locally); hosting cost in production |
| SQLite | No server; trivial deployment; ideal for prototypes | Limited write concurrency; poorer types and JSON; no template databases; gap with typical production setups |
| MySQL / MariaDB | Widespread, easy hosting | JSON support and some index and constraint types less expressive than PostgreSQL's (for example no partial indexes) |

**Justification.** PostgreSQL covers the identified needs: JSONB for account settings (ADR-0016), the constraints and indexes a growing application needs, and broad managed-hosting support. Template databases make fast isolated tests possible (ADR-0031), but that is a convenience for tests, not a reason to choose the production database.

**Version: at least 18, written in one place.** No document stated a PostgreSQL version, while the recipes of ADR-0075 differ by version. Fixing one exact version in the register was considered and not kept: a register that says "18" ages, and a project started later should take the version current at its start.

- **The register states a minimum, PostgreSQL 18.** Recipes may rely on what 18 provides (for example `NOT NULL … NOT VALID`, ADR-0075) and need no branch for older versions. Version 17 as the minimum was the alternative: available on every host, but it keeps the longer recipes and nothing in the register needs it.
- **Each project has one version number, in one place.** It is a single configuration value, read by the Compose file and by CI (ADR-0035); it is never repeated in several files. A project sets it once at its start, to the current stable version its host offers, at least 18.
- **Development, CI and production run that same major version.** With a newer version in development than in production, code could rely on a feature production lacks, and the failure would appear only at deployment.
- **The foundation's own value is 18,** so that "at least 18" is tested and not only claimed.
- **Moving to a newer major version is a deliberate act of each project,** never an automatic update (ADR-0038): it converts the stored data and is prepared and tested. Nothing in the register forces it.
- Each project checks that its host offers the version when it chooses a host (ADR-0040).
