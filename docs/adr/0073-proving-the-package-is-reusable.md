# ADR-0073: Proving the authentication package is reusable

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Authentication and organizations

- **Semantic versioning** with a changelog; a change that breaks usage raises the major version; Renovate (ADR-0038) proposes updates in derived projects.
- **A consumer test project** (`packages/auth/consumer-test/`): a minimal FastAPI application installing the package **from the built package**, not from the sources.
- **Real isolation.** The test runs in an environment containing only the built package, the consumer project and their declared dependencies: no sources reachable through the current directory, `PYTHONPATH` or a workspace dependency. Being in a subfolder of the repository does not by itself guarantee independence.
- **A small piece of business logic** in the consumer: a personal organization created by the transactional extension, with a foreign key to the account. It checks the boundary ADR-0072 promises.
- **Scenarios run in CI on every change to the package:** installation; migrations; sign-up, sign-in, password reset; the consumer implements the three ports (ADR-0072) and declares one extra sign-up field, which its extension receives and stores; a failing extension leaves no account, no organization and no queued email; upgrade from the previous published version with existing data, after which an existing account can still sign in and its business references are intact.
- **Support policy.** Upgrading is supported from the previous published version, which is the path the test proves. An upgrade may legitimately invalidate sessions for security reasons: accounts are preserved, not necessarily every token.

A version number alone does not guarantee that the package can be extracted; this test does.

**Depends on:** ADR-0038, ADR-0046, ADR-0072.
