# ADR-0046: Authentication module: a versioned package with its own security test suite

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Authentication and organizations

| Option | Pros | Cons |
| --- | --- | --- |
| **A versioned Python package (not published on PyPI), shipped with its security test suite (chosen)** | A fix becomes a dependency update for every project (Renovate, ADR-0038); projects inherit guarantees, not just code | Package boundary and release process to maintain; migrations shared between package and application |
| Code copied into each project | No packaging work | A security fix never reaches projects already created |
| Delegate everything to an external provider | No module to maintain | Every project depends on a third party from the first clone (see ADR-0017) |

**Justification.** Because the module is reused, its risk is replicated: it must be updatable like any dependency. The validation steps written in ADR-0017 to ADR-0019 become the package's test suite, so every project that updates the package inherits verified behavior.

**Discussion.**

- **Test suite contents.** Revocation, rotation, absolute and idle expiry, CSRF on login and logout, single-use reset token under concurrency, unknown account handled with a dummy hash, a burst of logins under the memory limit.
- **Migrations.** The package ships its own Alembic migrations as a separate branch, applied alongside the application's.
- **Versioning.** Semantic versions; security fixes released as patch versions and announced in the changelog.
- **Frontend.** Login, sign-up and reset pages stay in the application; they depend only on the API contract (ADR-0029).

**When it is extracted.** The package leaves the foundation for its own repository, with a tagged release, before a second project uses it, so no project copies it (`docs/starting-a-project.md`). The consumer test of ADR-0073 moves with it.

**Depends on:** ADR-0017, ADR-0018, ADR-0019, ADR-0038.
