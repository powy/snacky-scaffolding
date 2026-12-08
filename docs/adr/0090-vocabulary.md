# ADR-0090: Vocabulary: one name per concept, "account" for a person's registration, US English

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Repository and project structure

**What is decided.** Each domain concept has one name, used in code, database, API, interface, specs, tests and conversations, and recorded in `docs/glossary.md` (the owner's kit, conventions rule 7). Two names were in conflict and are settled here: a person's registration is an **account**, never a "user"; and everything is written in **US English**, from the code to the interface and this register. Agents drift into synonyms because each session sees only part of the code; a glossary written before the code is the cheapest guard.

**A person's registration.** The code used `user` (`users`, `user_id`, `owner_user_id`) while the prose, the pages and the package's ownership table said "account" (account deletion, account files, `/account/*`, ADR-0070, ADR-0072), for the same row.

| Option | Pros | Cons |
| --- | --- | --- |
| **"account" everywhere (chosen)**: `accounts`, `account_id`, `Account`; "user" is not used | One word from the database to the screen; matches the interface ("Your account", "Delete account") and most of the register's prose; "user" is ambiguous for a reader (the person at the screen, the record, a member?), "account" names the record only | Auth.js and Better Auth call a linked sign-in provider an "account"; here that is a **sign-in method** (ADR-0017), and the glossary says so, since agents trained on those libraries may confuse them; the package's tables are renamed before they exist (ADR-0072) |
| `user` in code, "account" as the interface's word | Matches Django and fastapi-users | Two words for one concept, which rule 7 forbids; the register's prose would keep mixing them |
| Two concepts: the person is a "user", the authentication record an "account" | Matches part of the old prose | One row and one identifier with two names: the synonym the rule exists against |

- **The person at the screen** is not a domain object. In prose they are "the person", "people", or a precise role (member, owner, operator, visitor); never "user".
- **"Owner" means only the organization role (ADR-0045).** The file belonging to an account had an `owner_user_id`; it becomes `account_id`, so "owner" has one meaning.

**Which English.** The register was written in British English ("organisation", "behaviour", "licence") while the code and the API used US spelling (`organization_id`, `OrganizationContext`), and nothing said which English the interface uses.

| Option | Pros | Cons |
| --- | --- | --- |
| **US English everywhere, the register rewritten (chosen)** | One spelling from the code to the screen to the documents, so a search finds every occurrence; matches the libraries, the API and what agents write by default | A one-time rewrite of the register (done with this decision); quotations and titles of external sources keep their own spelling |
| US English in code and interface, British prose kept | No rewrite | The register and the product spell the same word differently, and someone will "fix" one of them |
| British English in the interface too | Matches the old prose | `organization` in code, "Organisation" on screen; agents write US English by default, so it would need a check |

- The English interface messages (ADR-0076) are US English; the French draft is unaffected.
- Fixed short forms are allowed only where already decided: `/api/orgs/…` and `/o/{organization_id}` in paths (ADR-0054), `org/…` in storage keys (ADR-0055).

**The glossary.** `docs/glossary.md` holds every domain term of the foundation in the kit's format (term, meaning, code name, not to be confused with or not to use), and exists from the project's first commit. A new domain concept is added there first, in the same pull request as its code. The existing names are not renamed for their own sake; this decision renames only what conflicted.

**Depends on:** ADR-0004, ADR-0016, ADR-0017, ADR-0044, ADR-0045, ADR-0054, ADR-0055, ADR-0070, ADR-0072, ADR-0074, ADR-0076.
