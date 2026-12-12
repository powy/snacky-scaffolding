# build(infra): add the Compose services and the database roles

- **Task ID:** 2026-12-12-0357Z_none_services-and-roles
- **Spec / slice:** none
- **Ticket:** none
- **PR:** none yet · Stack: 1 of 17 on build/services-and-roles, base main
- **Feature flag:** none

## Context
Docker Compose now provides the development database, the disposable test database and Mailpit, with ports, names and the PostgreSQL version read from the environment. An initialization script creates the owner role, the application role and, on the test server only, the test administrator role (ADR-0032, ADR-0035, ADR-0081, ADR-0020). The test database keeps its data in memory with `fsync`, `synchronous_commit` and `full_page_writes` off; the development database keeps the defaults. The tasks `services:dev`, `services:test` and `test:services` are added, and a `services` job in CI runs the last one against real services, started under a throwaway project name and free ports.

## Decisions made during the work
- To confirm: the test administrator role is a member of the owner role with `INHERIT TRUE, SET TRUE`, besides `CREATEDB`. PostgreSQL refuses to copy a template database to a role that neither is a superuser nor has the owner's rights ("permission denied to copy database"), seen against the real server. Alternative: `CREATEDB` alone, with each template marked as a template by the test code. If wrong, the grant in `infra/postgres/initdb/10-roles.sh` is narrowed. Logged in the agent-log.
- To confirm: the Compose file holds the defaults (`${VAR:-default}`, as ADR-0035 says) and `.env.example` repeats them; a unit test fails when the two differ. The PostgreSQL version is the major number only (`18`), so a minor update needs no change; ADR-0007 asks for one place for the version, and this makes two, kept equal by the test. Alternative: no defaults in the Compose file, which then fails without a `.env`.
- To confirm: the application database grants `CONNECT` to the owner and application roles only, and `TEMPORARY` and `CREATE` to nobody by default. This is the most cautious reading of ADR-0081; temporary tables for the application role can be granted later.
- To confirm: `.env` is loaded by mise (`[env] _.file`) rather than by Compose's own `--env-file`, since Compose reads `.env` from the folder of the Compose file (`infra/`) and refuses a missing file given on the command line. A value in `.env` wins over one in the calling shell.
- To confirm: the `services` job and the `test:services` task are added in this change, with their path rules in `ci_plan.py`, so the role proofs run on every pull request touching `infra/`, `.env.example`, `mise.toml` or the checks. Alternative: run them by hand only.
- To confirm: the Mailpit image is pinned to `v1.29.0`, which Renovate can read; the PostgreSQL image tag is built from the variable, so Renovate does not propose a PostgreSQL major.

## Findings
- The healthcheck uses `pg_isready -h 127.0.0.1`: the temporary server of the image's initialization listens on its socket only, so a socket check reports healthy before the roles exist.
- A relative path in the Compose file is relative to its own folder, not to the repository root, so `--project-directory .` would have broken the script mount.

## Open points
- Nothing has been seen on GitHub: the `services` job, and the `checks` aggregate with its new dependency, still have to run there.
- `.env.example` was not committed with this change (see the blocked item of the session): the two unit tests that read it, and the one that compares it with the Compose file, fail until it exists. Its content is the list of variables with the defaults used in `infra/docker-compose.yml`.
- On the machine where this was built, an untracked, locally excluded `pr-title.yml` workflow fails `zizmor` and two workflow tests; it is not part of the repository.

## How to check
From a fresh checkout of the branch, with Docker:
1. `mise run test:services` starts its own copy of the services and removes it; 15 tests pass.
2. `mise run services:test` then `docker compose exec -T postgres-test psql -U postgres -d app_test -c "show fsync"` prints `off`; `services:dev` and the same command on `postgres` print `on`.
3. `mise run lint`, `mise run typecheck`, `mise run test:unit`.

To verify on GitHub: the `services` job passes in the pull request, and `checks` waits for it; a change to `infra/docker-compose.yml` alone starts `services` and `unit`.

## Verification
- `mise run test:services`: 15 passed (about 60 s), covering healthy services, durability off on the test server and on in development, the application role refused a table and `SET ROLE app_owner`, the owner refused `SET ROLE postgres`, `CREATE ROLE` and `CREATE DATABASE`, a stranger role refused, the test administrator cloning and dropping a database but refused `CREATE ROLE`, a second copy beside the first, and both images present for `amd64` and `arm64`.
- Seen failing: with the owner role created as a superuser, the three owner tests fail; the original script restores them.
- `ruff check`, `ruff format --check` and `mypy`: clean. `test:unit`: 403 passed and 5 failed, of which 3 read the missing `.env.example` and 2 come from the untracked workflow above.
- Red-test gate: the tests were written with the code against the real server, so no separate approval step was taken.
- Review: not run.
