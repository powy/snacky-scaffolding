# ADR-0008: Data access layer: SQLAlchemy 2.0

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Backend

| Option | Pros | Cons |
| --- | --- | --- |
| **SQLAlchemy 2.0 with typed models (chosen)** | Reference ORM in Python; typed models (`Mapped[...]`); drops to SQL when needed; native Alembic support | Large API; session and relationship-loading rules take time to master |
| SQLModel | One model for table and API schema; less code | Its examples encourage one model for table and API (separate models are possible but rely on convention); thin layer over SQLAlchemy, which complex queries use directly anyway |
| Hand-written SQL (psycopg) | Full control; no magic; optimal queries | Manual mapping; repetitive CRUD code; migrations handled separately |

**Justification.** SQLAlchemy 2.0 is chosen for explicit control (sessions, loading strategies, SQL expressions) and maturity. Database models (SQLAlchemy) stay separate from API schemas (Pydantic) so the API never mirrors a table by accident and a column can change without changing the contract. This separation is a project rule, not something SQLModel prevents: SQLModel also allows distinct table and public models.

**Depends on:** ADR-0007.
