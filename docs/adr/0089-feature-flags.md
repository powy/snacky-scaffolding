# ADR-0089: Feature flags: release flags in the typed configuration

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Repository and project structure

**What is decided.** Unfinished work is merged to `main` behind a release flag, so every pull request can merge without exposing it. Flags are part of the backend's typed configuration: one list in code, off by default, overridable per environment, read at start. They hide unfinished work and nothing else: operational kill switches, experiments, and gates by plan or permission are other kinds of flags, decided by each project when it needs them. The owner's project kit requires the flags (conventions rule 14); the register had no mechanism, and the first agent needing one would have invented its own (ADR-0005).

| Option | Pros | Cons |
| --- | --- | --- |
| **Flags in the typed configuration (chosen).** One typed list in the backend, values per environment from environment variables; the frontend receives the flags it needs through `GET /api/config` (ADR-0082) | No dependency, table or service; one image for every environment; release flags are static by nature, so nothing is lost | Changing a flag needs a restart or a deployment; no rollout per organization or account |
| Flags in the database | Switched without a deployment; can target organizations (a beta) | A table, an administration screen, caching, audit (ADR-0077) and retention (ADR-0079) entries, all for flags meant to live a few weeks |
| An external flag service (OpenFeature with Unleash, GrowthBook, Flagsmith or similar) | Targeting, gradual rollout, experiments | One more service to host or pay for in every project (ADR-0040), for needs release flags do not have |
| No flags: unfinished work stays on branches | Nothing to build | Contradicts the kit; long branches conflict when agents work in parallel through the merge queue (ADR-0043) |

**Rules.**

1. **Definition.** Every flag is declared in one file of the backend, in `core/`, with its name (snake_case), a one-line description, a link to its spec or ticket, its default value, and whether the frontend needs it. A new flag is off by default. Each flag can be overridden per environment by one environment variable (`FLAG_<NAME>`), read once at start with the other settings; it is never read again while the process runs.
2. **One way to read a flag.** The backend reads flags only through the settings object. The frontend reads only the flags marked for it, through `GET /api/config` (ADR-0082); that answer is public, so a flag's name says nothing that must stay private. The flags' state is written to the start-up log (ADR-0050); changes are traced in the deployment configuration.
3. **Checks at the edge only.** On the backend, a route dependency answers 404 while the flag is off, the same answer as for anything that does not exist for the caller (ADR-0045). On the frontend, the routes and menu entries are hidden. The backend is always gated too, never the interface alone. The core never reads a flag: when it must behave differently, it receives the decision as an argument, like the time or the configuration (ADR-0047).
4. **The API schema does not depend on flags.** A flagged route stays in the OpenAPI schema, so the generated client and its freshness check (ADR-0029) give the same result whatever the configuration. Unfinished endpoints are visible in the schema; for a release flag, which guards no data, that is accepted.
5. **Data is never behind a flag.** Migrations ship with the code and follow ADR-0075 (expand first). A flag is not a compatibility boundary: when it changes what is written, the change follows the add-first, remove-later sequence of ADR-0075 and ADR-0082. A task already queued works whatever the flag's state (ADR-0052).
6. **Tests.** The backend and frontend suites run with every flag on, so the path being built, which is the one that stays, is tested everywhere. Each flag has at least one test with the flag off: its routes answer 404, its entries are hidden. The end-to-end tests run the image with the production defaults (ADR-0082), the configuration that will actually run.
7. **Marking and removal** (kit rule 14). Every line that exists only for the flag (the check, the old path kept beside the new one, the definition) carries a comment `FLAG-CLEANUP(<name>): <what to remove and when>`. The flag is listed in the feature's spec. Removing it is a task of its own, after validation in production, using `git grep "FLAG-CLEANUP(<name>)"` to find every place.
8. **CI.** A blocking check: every declared flag has at least one `FLAG-CLEANUP(<name>)` comment, and every such comment names a declared flag. A non-blocking warning lists the flags older than 8 weeks, their age computed from git history (the first commit declaring them), so nobody writes a date; the job fetches the history it needs.

- **Why static configuration.** Release flags are temporary and their value changes rarely, at release time. Managing them through configuration and redeployment is the practice recommended for them (Hodgson, on Martin Fowler's site); switching at runtime is what operational flags need, and they are outside this decision. GitLab, which develops with many flags, also keeps one declared definition per flag, off by default, and checks in development and tests that every flag used is declared.
- **Why every flag on in tests.** Testing the configuration expected in production and the configuration with every flag on are both recommended (Hodgson); GitLab runs its tests with flags on and tests the off path in a separate case. Here the end-to-end tests cover the production configuration, the suites cover the path being built, and one test per flag covers the off path.
- **Why the checks sit at the edge.** One place decides and the code using the decision receives it, which keeps the business rules pure (ADR-0047) and testable without the flag system. A flag read inside the core spreads conditions that are hard to find and remove.
- **Why 8 weeks.** Release flags should live "a week or two" (Hodgson); GitLab allows four months to its work-in-progress flags and reports older ones. Eight weeks leaves room for a feature built in several slices and still catches a forgotten flag. The warning does not block: a check that fails on a date would block unrelated pull requests on the day it fires.
- **Considered and not kept.** A required expiry date on each flag, or a test that fails past it ("time bomb"): the age computed from git gives the same signal without a field to fill or a pull request blocked. A cap on the number of flags: the age warning catches the real problem, flags left behind. OpenFeature now: one more dependency and abstraction with a single use (ADR-0047); it remains the path for a project that needs runtime switching or targeting, and since every check goes through the settings object, the move stays local.
- **When to revisit.** A project that needs to switch a flag without deployment, or to target organizations or accounts, writes its own decision for those flags (database or external service, through OpenFeature); release flags keep this mechanism.

**Depends on:** ADR-0005, ADR-0029, ADR-0043, ADR-0045, ADR-0047, ADR-0050, ADR-0052, ADR-0075, ADR-0082.

## Sources

- [Hodgson, Feature Toggles (aka Feature Flags), martinfowler.com](https://martinfowler.com/articles/feature-toggles.html)
- [Feature flags in the development of GitLab](https://docs.gitlab.com/development/feature_flags/)
- [GitLab, feature flag controls](https://docs.gitlab.com/development/feature_flags/controls/)
- [Mahdavi-Hezaveh, Dremann and Williams, Software development with feature toggles: practices used by practitioners (EMSE 2021)](https://link.springer.com/doi/10.1007/s10664-020-09901-z)
- [Uber, Introducing Piranha](https://www.uber.com/blog/piranha/)
- [OpenFeature Python SDK](https://openfeature.dev/docs/reference/sdks/server/python)
