# ADR-0001: Repository layout: monorepo

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Repository and project structure

| Option | Pros | Cons |
| --- | --- | --- |
| **Monorepo, no monorepo tooling (chosen)** | One PR changes the API, the generated client and the frontend together; one CI; one place to clone, review and document | CI must filter by path to avoid running everything; larger repository |
| Two repositories (backend, frontend) | Independent lifecycles and permissions; simpler CI per repository | API changes split across two PRs; client version synchronization; contract drift between the two |
| Monorepo with Nx or Turborepo | Build cache, dependency graph, incremental tasks | Heavy, JavaScript-centric tooling; little value with two applications |

**Justification.** Backend and frontend share a contract (the OpenAPI schema) that must change atomically: an API change and the frontend code that uses it belong in the same commit. With only two applications, path filters in CI give most of what Nx or Turborepo would, without the extra tooling.

**Discussion.** An atomic PR is not an atomic deployment: the API and the frontend can still be deployed at different moments, so an API change stays backward compatible for at least one release (add before remove). CI path filters must include what both sides share: the OpenAPI schema, lockfiles and the CI configuration itself.

**Depends on:** none.
