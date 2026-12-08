# ADR-0023: Frontend routing: TanStack Router

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Frontend

| Option | Pros | Cons |
| --- | --- | --- |
| **TanStack Router (chosen)** | Routes, path params and search params fully typed; file-based routes; simple auth guards (`beforeLoad`); integrates with TanStack Query; upgrade path to SSR through TanStack Start | Younger and less widespread than React Router |
| React Router (library mode) | Best known; abundant documentation | Weaker typing of params in library mode; project direction pushes toward its framework mode |
| Wouter | Very small, minimal API | No data loading, no advanced typing |

**Justification.** TanStack Router types path and search params fully in its standard setup; React Router offers comparable typing mainly through type generation in its framework mode, less in library mode. TanStack Router also keeps the SSR option of ADR-0022 open without changing router. Route guards such as `beforeLoad` only improve the experience; the API is what actually authorizes every operation.

**Depends on:** ADR-0022.
