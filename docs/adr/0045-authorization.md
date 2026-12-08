# ADR-0045: Authorization: one permission function

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Authentication and organizations

| Option | Pros | Cons |
| --- | --- | --- |
| **A single `can(account, action, resource)` function, trivial at first, used through a FastAPI dependency (chosen)** | Authorization separate from authentication; one place to change and test the rules | Discipline needed so nobody adds ad-hoc checks |
| Role checks scattered in routes | Fast for the first routes | Rules duplicated and inconsistent; hard to audit or change |
| Policy engine (Casbin, Oso, OPA) | Expressive policies, sometimes managed outside the code | Extra dependency and concepts, premature for simple rules |

**Justification.** Even trivial rules (owner or member) benefit from living in one function: they are tested as a table of cases, and making them richer later never requires touching every route. The API enforces; the frontend only uses the same rules to hide what an account cannot do.

**Discussion.** List endpoints cannot call `can()` row by row, so they use query scopes built from the same rules (ADR-0044). If rules grow complex (attribute-based or customer-defined), a policy engine replaces the function's body, not its callers.

**Depends on:** ADR-0044.
