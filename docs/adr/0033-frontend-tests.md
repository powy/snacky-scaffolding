# ADR-0033: Frontend tests: Vitest + Testing Library + MSW

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Testing

| Option | Pros | Cons |
| --- | --- | --- |
| **Vitest + Testing Library + MSW (chosen)** | Vitest reuses the Vite configuration and is fast; Testing Library tests what the person sees; MSW mocks the API at network level | Simulated DOM, not a real browser |
| Jest + Testing Library | Very well known | Separate configuration from Vite (transforms, ESM); slower |
| Playwright component testing | Real browser | Slower; still little used for this purpose |

**Justification.** Vitest is the natural test runner for a Vite project: same config, same transforms, no duplication. Frontend unit tests target component and form logic; real browser journeys are covered by end-to-end tests (ADR-0034).

**Discussion.**

- **What frontend unit tests cover.** Form validation and error mapping (ADR-0025), conditional rendering (loading, empty, error states), small hooks and utilities. Full journeys across pages are left to Playwright (ADR-0034), which is slower but tests the real browser and the real API.
- **Simulated DOM.** Tests run in jsdom or happy-dom: fast, but no real layout, CSS or browser APIs. Vitest also offers a browser mode that runs component tests in a real browser through Playwright, a middle ground if a component depends on real rendering.
- **MSW.** Mocks are declared at the network level, so components use the real generated client (ADR-0029) and real TanStack Query hooks. The same handlers can serve a frontend-only development mode when the backend is not running.
- **Why the Vite dependency matters.** Vitest reads the same configuration (aliases, plugins, environment variables) as the dev server and the build; with Jest, each of these must be reproduced, and differences cause tests that pass while the app fails, or the reverse.
- **Coverage.** Vitest reports coverage natively; the CI publishes it but does not enforce a threshold on the frontend, where behavior is better covered by end-to-end tests.
- **Isolation.** Each test gets its own QueryClient with retries disabled, so no state leaks between tests and failures surface immediately.
- **Mock drift.** MSW handlers can drift from the real server even with a generated client; contract tests and end-to-end journeys (ADR-0034) catch what mocks hide.

**Depends on:** ADR-0022 (Vite). If ADR-0022 moved to Next.js, Vitest would still work but would lose the shared-configuration advantage.
