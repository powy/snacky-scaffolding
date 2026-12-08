# ADR-0035: Tool versions and tasks: mise

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Tooling, CI/CD and license

| Option | Pros | Cons |
| --- | --- | --- |
| **mise (chosen)** | One file pins every tool version (Node, pnpm, uv, and others); also defines environment variables and tasks; same commands on Linux, WSL 2 and macOS (ADR-0088) | One more tool to install and learn |
| just, plus separate version managers (nvm or fnm for Node, uv for Python) | Simple, readable task runner; cross-platform | Versions managed by several tools; more setup instructions |
| Makefile | Present on every Linux machine; universally known | Poor Windows support; tricky syntax (tabs, escaping); no version management |
| Dev Containers | Whole environment in a container, identical for everyone | Heavy; editor-dependent; slower file I/O on some systems |

**Justification.** A new contributor (or an agent, or CI) should get the right tool versions and the project commands from a single file and a single command. mise solves both versions and tasks, so AGENTS.md (ADR-0004) only needs to list `mise` commands.

**Discussion: what mise does and how it is used.**

- **Version manager.** Like nvm or pyenv, but for many tools at once. Versions are declared in `mise.toml` at the repository root; when a terminal enters the folder, mise puts those exact versions on the PATH.
- **Task runner.** Tasks are declared in the same file and run with `mise run <task>`; they can depend on each other.
- **Daily use.** After cloning: `mise run setup` (installs every pinned tool, then dependencies, services, migrations and seed data), then `mise run dev`, `mise run test`, `mise run e2e`. CI uses the same commands.
- **Split with uv.** mise pins Node, pnpm and uv; uv installs the Python version pinned exactly in `.python-version` (the `requires-python` range in `pyproject.toml` only states compatibility), so Python versions are not managed twice. Every tool version is exact, never a range or `latest`, and CI installs from frozen lockfiles (`uv sync --locked`, `pnpm install --frozen-lockfile`): both fail when the lockfile no longer matches the project, instead of updating it. The dev task starts the services, waits for their health checks, then runs the API, the worker and the frontend in parallel. The worker (ADR-0052) is part of the default command: without it, queued emails are never sent and nothing reports an error, so a fresh clone would show a healthy application whose verification email never arrives. The setup task goes as far as a working account: it installs, starts the services, migrates the database and seeds the demo data (Default Content, C10).
- **Nothing environment-specific is hard-coded.** Ports (API, frontend, PostgreSQL, test database, Mailpit, S3 emulator), the Docker Compose project name (`COMPOSE_PROJECT_NAME`), database names and the local storage folder are read from configuration, each with a default in `.env.example`; `docker-compose.yml` uses `${VAR:-default}`, and Vite and the Python settings read the same variables. Without any change, behavior is identical; with a local `.env`, several copies of a repository, or several projects derived from this foundation, run side by side on one machine without sharing ports, containers, databases or files. How a developer assigns values per copy is a working method, outside the foundation.
- **Container engine.** Services run with Docker Engine, the same engine as in CI (ADR-0086); tasks call `docker compose`.

```toml
# Exact versions and commands are illustrative; versions are updated through Renovate (ADR-0038)
[tools]
node = "24.11.1"
pnpm = "10.20.0"
uv = "0.9.5"
lefthook = "2.0.2"
# The scanners of ADR-0078 run as pinned binaries and are pinned here too, at the
# versions current when the project is built: betterleaks (ADR-0092), osv-scanner, zizmor,
# squawk, trivy.

[env]
COMPOSE_FILE = "infra/docker-compose.yml"

[tasks.setup]
description = "Install dependencies and git hooks, start services, migrate, seed"
run = [
  "mise install",
  "uv sync --locked --directory backend",
  "pnpm install --frozen-lockfile --dir frontend",
  "lefthook install",
  "mise run services:dev",
  "mise run migrate",
  "mise run seed",
]
# On native Windows, mise runs this instead of `run`: the refusal of ADR-0088
# (message shortened here; `mise.toml` holds the full one)
run_windows = [
  "echo This project does not run on native Windows. See docs/adr/0088-development-platforms.md",
  "exit 1",
]

[tasks.migrate]
description = "Apply every migration branch (ADR-0011)"
run = "uv run --directory backend alembic upgrade heads"

[tasks."db:revision"]
description = "Create a migration in the application's series (ADR-0011)"
run = "uv run --directory backend alembic revision --autogenerate --head app@head"

[tasks.seed]
description = "Create the demo account, its personal organization and a few items"
run = "uv run --directory backend app seed"

[tasks."services:dev"]
description = "Start the development database and Mailpit, wait until healthy"
run = "docker compose up -d --wait postgres mailpit"

[tasks."services:test"]
description = "Start the disposable test database and Mailpit, wait until healthy"
run = "docker compose up -d --wait postgres-test mailpit"

[tasks."dev:api"]
depends = ["services:dev"]
run = "uv run --directory backend fastapi dev src/app/main.py"

[tasks."dev:worker"]
depends = ["services:dev"]
run = "uv run --directory backend procrastinate --app=app.platform.tasks.app worker"

[tasks."dev:web"]
run = "pnpm --dir frontend dev"

[tasks.dev]
description = "API, worker and frontend together"
depends = ["dev:api", "dev:worker", "dev:web"]

[tasks.test]
depends = ["services:test"]
run = "uv run --directory backend pytest -n auto"
```

**Depends on:** ADR-0011, ADR-0038, ADR-0052, ADR-0078, ADR-0086, ADR-0088.
