# ADR-0006: Backend framework: FastAPI

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Backend

| Option | Pros | Cons |
| --- | --- | --- |
| **FastAPI (chosen)** | Pydantic validation and serialization at the boundary; OpenAPI schema generated from the code; simple dependency injection; async-native; very common in Python job offers | No batteries: auth, admin, migrations and structure are chosen and assembled |
| Django + Django Ninja (or DRF) | Auth, admin, ORM, migrations and email built in; very mature; fastest path to a complete back office | ORM and project structure imposed; async support partial; OpenAPI quality depends on the API layer added on top |
| Litestar | Close to FastAPI, more structured (DTOs, official SQLAlchemy plugins), good performance | Much smaller community and job market; fewer examples for developers and agents |

**Justification.** FastAPI fits an API-only backend consumed by a separate SPA: Pydantic models define requests and responses, the OpenAPI schema is generated from the code and produces the TypeScript client (ADR-0029), dependency injection is simple and async is native. Django Ninja offers the same OpenAPI-and-Pydantic approach on top of Django, so this is not a FastAPI exclusive; the difference is the surrounding framework. Limits to keep in mind: the generated contract catches structural changes the frontend relies on (renamed or removed fields, changed types), not semantic ones; Pydantic validates the shape of inputs, not business invariants or database constraints, which stay in services and in PostgreSQL.

**Discussion.** Django (with Django Ninja) is the strongest alternative, mainly for its admin, built-in auth and mature ecosystem. The cost of FastAPI is assembling those pieces: auth (ADR-0017) and, when needed, an admin interface (for example SQLAdmin on top of SQLAlchemy). If authentication and back-office screens turn out to be central to a project, the comparison is redone on total implementation and maintenance cost, not on the API contract alone.
