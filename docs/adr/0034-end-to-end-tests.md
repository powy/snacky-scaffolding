# ADR-0034: End-to-end tests: Playwright (TypeScript)

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Testing

| Option | Pros | Cons |
| --- | --- | --- |
| **Playwright in TypeScript, against the full stack in docker compose (chosen)** | Chromium, Firefox and WebKit; auto-waiting, so few flaky tests; traces and videos on failure; most complete API and tooling (codegen, UI mode) | Slower tests; full stack to start in CI |
| Cypress | Excellent interactive debugging | Weaker multi-tab and multi-domain support; advanced parallelism is paid |
| Playwright in Python (pytest-playwright) | Same language as the backend; shared pytest fixtures | Fewer examples; tooling targets TypeScript first |

**Justification.** Playwright is a robust and widely used end-to-end tool. The reference journey (sign up, request a password reset, read the link in Mailpit, log in with the new password) exercises a complete flow, and TypeScript gives access to the generated client types and the most complete tooling. The stack under test is the production image in its production settings, with the worker (ADR-0052) and the database, behind a small HTTPS proxy (ADR-0082): the reference journey reads an email that only the worker sends, and the session cookie is the production one. Its first acceptance test is the cookie test of ADR-0082. Auto-waiting reduces flaky tests but does not remove real race conditions in the application. Beyond the happy path, tests cover expired links, access denial, reuse of a reset token and isolation between accounts; each worker uses its own accounts and resources.

**Depends on:** ADR-0020, ADR-0021.
