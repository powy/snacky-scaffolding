# ADR-0032: Postgres for tests: docker compose service

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Testing

| Option | Pros | Cons |
| --- | --- | --- |
| **Dedicated `postgres-test` service in docker compose, separate from the development database, with disposable data (tmpfs, no volume) and durability turned off (`fsync=off`, `synchronous_commit=off`, `full_page_writes=off`); CI starts the same service with the same mise command (chosen)** | Same image and version as development; started once; nothing test-specific in the code | docker compose must be running before tests (a mise task handles it) |
| Testcontainers (container started by the test suite) | Self-contained tests, nothing to start beforehand | Container start-up on every session; Docker socket access can be awkward on Windows or in some CI setups |
| The same Compose service locally, a GitHub service container in CI | A slightly faster start in CI | Two set-ups to keep identical, one of which exists only on GitHub; what passes locally would not pass in CI for the same reason |
| Locally installed Postgres (pytest-postgresql) | No Docker | Version depends on each machine; installation differs per OS |

**Justification.** docker compose already runs the development services, so tests reuse the same image and version. Durability settings such as `fsync` and `full_page_writes` apply to the whole PostgreSQL server, not to one database, so they are turned off only on a separate test server whose data is disposable. The development database keeps default durability: data worth keeping never shares a server with these settings.

**Depends on:** ADR-0031.

## Sources

- [PostgreSQL: WAL settings, server-wide scope of fsync and full\_page\_writes](https://www.postgresql.org/docs/17/runtime-config-wal.html)
