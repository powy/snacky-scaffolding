# ADR-0003: Code organization: feature modules with light internal layers

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Repository and project structure

Three separate questions are often merged into one. **Where related code lives** (by feature or by layer). **Which dependencies business logic may have** (plain layers, or ports and adapters, also called hexagonal architecture). **How isolated each piece is from infrastructure**, which decides what can be tested without a database. A feature folder can hold a hexagonal design or a straightforward SQLAlchemy service; the two are compatible, not alternatives.

**Where code lives.**

| Option | Pros | Cons |
| --- | --- | --- |
| **By feature, with light internal layers (chosen)**: `features/items/` with router, service, models, schemas | Code that changes together sits together; clear ownership per module; adding or removing a feature is local; focused context for an agent (an expected benefit, not a proven one) | Shared code needs a narrow, disciplined `core/`; boundaries between features must be defined and enforced |
| By layer: `routers/`, `services/`, `models/` | Familiar from tutorials; simple for very small applications | One change touches several distant folders; feature boundaries exist only in people's heads |
| By use case (vertical slices in the strict sense): one module per operation such as `create_item` or `publish_item` | Each operation picks the internal design it needs; no mandatory layer chain | More files early on; heavier than needed for simple CRUD |

**How isolated logic is from infrastructure.**

| Implementation | What can be tested without a database |
| --- | --- |
| Service calls SQLAlchemy directly | Nothing that touches data; covered by integration tests on a real database (ADR-0031) |
| Substantial rules extracted as pure functions, called by the service | Those rules, with plain unit tests |
| Service depends on a small persistence interface | Orchestration, with a fake implementation; the real adapter is integration-tested |

**Justification.** The decision rests on locality of change, explicit module ownership and dependencies that are enforced rather than hoped for. Inside each feature, the default is pragmatic: pure functions for substantial business rules, direct SQLAlchemy for simple CRUD, and an interface only where it brings a concrete testing or integration benefit. Full ports and adapters everywhere is not adopted because of today's business complexity and maintenance cost, not because it only pays off with several databases: its original motivation is testing behavior independently of UI, database and external services. A feature that grows complex can adopt it on its own.

**Discussion.**

- **Start simple, split when needed.** A feature starts with `router.py`, `service.py`, `models.py`, `schemas.py`. When it becomes hard to navigate, it splits into use-case modules. No feature gets five files for one trivial endpoint just to match a template.
- **Repositories.** A `repository.py` is added for persistence isolation or real query reuse, never as a layer that renames each SQLAlchemy call.
- **Transaction ownership.** The outer use case owns the transaction; lower-level functions never commit on their own. Otherwise a workflow calling two services can commit the first change and fail halfway through the second. This follows SQLAlchemy's guidance to keep session and transaction lifecycle outside data-specific operations.
- **Three levels.** Every business feature needs capabilities that are neither infrastructure nor its own: the organization context and `can()` (which read memberships), the audit writer (which writes `audit_events`), the `files` table with its routes and tasks, the task interface. "No imports between features" and "`core/` holds infrastructure only" cannot both hold for them, so they get a level of their own.

  | Option | Pros | Cons |
  | --- | --- | --- |
  | **Three levels (chosen).** `core/`: infrastructure, no business table. `platform/`: shared capabilities (organizations, accounts, audit, files, tasks), each with a public `api.py`. `features/`: business features (`items`, and what a project adds), which use the `api.py` of platform features and never each other | Each capability has a home; the rule is short and checked by a tool; a business feature is removed or added without touching anything else, which is what a base project needs | One more notion; a new module must be classed as platform or business |
  | The shared capabilities in `core/` | Two levels only | `core/` owns business tables and rules and becomes the place where everything shared ends up, which this decision set out to prevent |
  | No levels: any feature may use another's `api.py`, provided there is no cycle | Nothing new to learn | Business features come to depend on each other; removing or changing one touches the others, with the cycle check as the only guard |

  - The level is a folder, so it is visible in the tree and the tool's contract is one line: each folder uses only the ones below it, `workflows` → `features` → `platform` → `core`. Keeping platform features inside `features/`, with a list of names in the tool's configuration, was the alternative; it hides the distinction.
  - Platform features use each other through `api.py`, without cycles. A business feature never imports another business feature; when two must work together, the code goes in `workflows/`.
  - A module is platform when business features need it to do their own work; otherwise it is business. `platform/` is expected to change rarely in a derived project.
- **Boundaries between features.**
  - Feature dependencies form an acyclic graph. Forbidding mutual imports between pairs is not enough: `accounts → organizations → files → accounts` is still a cycle.
  - A platform feature is used through its `api.py`, from the start: it has several consumers by definition.
  - ORM models, repositories and routers are internal; public operations return explicit values or DTOs, never ORM objects.
  - A workflow spanning several features lives in `workflows/` rather than inside one of them.
  - Import Linter enforces these contracts in CI (forbidden imports, protected modules with allowed importers). Its forbidden contracts also check indirect imports by default, which must be configured carefully when access through a facade is intended.
- **Frontend boundaries.** Features do not import each other; pages and routes compose them. This rule is borrowed from Bulletproof React and Feature-Sliced Design without adopting either structure wholesale. dependency-cruiser enforces it in CI, the frontend's counterpart of Import Linter: one rule forbids a file in `features/<name>/` from importing another feature folder, a second forbids cycles; its configuration lives in `frontend/.dependency-cruiser.cjs`.

  | Option | Pros | Cons |
  | --- | --- | --- |
  | **dependency-cruiser (chosen)** | One rule covers every feature, present and future (a pattern that refers to the importing feature's own name); detects cycles; the tool the owner's project kit names for architecture checks | One more development tool, run in CI |
  | Biome's `noRestrictedImports`, already in the project | No new tool | A pattern cannot say "any feature but this one", so each feature needs its own configuration block, which a new feature forgets |
  | No tool | Nothing to set up | The rule depends on review; the backend's equivalent is checked, the frontend's would not be |
- **What belongs in `core/`.** Being used everywhere is not enough. `core/` holds infrastructure and no business table; behavior stays in the owning feature, platform or business. `core/` never imports from `platform/` or `features/`. Application assembly (registering routers, wiring adapters, exception handlers) lives in `main.py` or a bootstrap module, which is allowed to know the features.

| Shared infrastructure (`core/`) | Owned by a platform or business feature |
| --- | --- |
| Email transport | Which email is sent, and when |
| Database session factory, unit-of-work helper (ADR-0009) | Item queries and ownership rules (`features/items/`) |
| Logging setup | Business audit events (`platform/audit/`) |
| `FileStorage` interface and its implementations (ADR-0055) | The `files` table, upload routes and cleanup tasks (`platform/files/`) |

- **Conventions, stated honestly.** FastAPI's documentation shows a `routers/` folder as an example; it does not mandate any layering or feature folders. Python naming follows PEP 8. Kebab-case TypeScript filenames are a team convention, and framework-required filenames (such as router route files) keep their own rules. Code and comments are in English; the UI language is a product decision. Whether a layered layout breaks down at a given number of entities depends on coupling and change patterns more than on any count.

```
backend/src/app/
  main.py         application assembly: routers, adapters, exception handlers
  db/models.py    model registry for migrations and relationships; assembly code too
  core/           config, db session, unit of work, email transport, storage interface, logging
  platform/       shared capabilities, each with api.py
    organizations/  memberships, OrganizationContext, can()
    accounts/       profiles, settings, terms acceptance
    audit/          audit_events and its writer
    files/          files table, upload routes, cleanup tasks
    tasks/          the task interface (ADR-0053)
  features/
    items/        router.py service.py models.py schemas.py
  workflows/      orchestration spanning several features, when needed
frontend/src/
  routes/         file-based routes (ADR-0023); compose features
  features/       auth/ profile/ organizations/ items/, no imports between them
  components/ui/  shared components (ADR-0042)
  lib/api/        generated client (ADR-0029), never edited
```

**Assembly exceptions.** Two mechanisms legitimately need every feature's models: Alembic autogeneration and SQLAlchemy relationships between features (for example an item's owner). A single registry module (`app/db/models.py`) imports all feature models for metadata discovery; relationships across features are declared by class name, and only the registry and migrations may import another feature's models. Business code still goes through public APIs. DTO boundaries do not split transactions: the outer use case passes the same session to every operation it calls, so a workflow touching several features commits once.

**Depends on:** ADR-0006, ADR-0008, ADR-0031.

## Sources

- [Vertical slice architecture (Jimmy Bogard)](https://www.jimmybogard.com/vertical-slice-architecture/)
- [Hexagonal architecture (Alistair Cockburn)](https://alistair.cockburn.us/hexagonal-architecture/)
- [Import Linter contracts](https://import-linter.readthedocs.io/)
- [Bulletproof React](https://github.com/alan2207/bulletproof-react)
- [Feature-Sliced Design](https://feature-sliced.design/)
- [FastAPI: bigger applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/)
- [dependency-cruiser](https://github.com/sverweij/dependency-cruiser)
- [Biome, noRestrictedImports](https://biomejs.dev/linter/rules/noRestrictedImports)
- [GitLab, frontend package boundaries](https://docs.gitlab.com/development/fe_guide/package_boundaries/)
