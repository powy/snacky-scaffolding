# ADR-0054: Organization targeted by a request

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Authentication and organizations

**What is decided.** An account can belong to several organizations. For a resource that belongs to an organization, this decides how a request tells the server which organization it targets. Out of scope: which resources belong to an organization (ADR-0044) and access control. Membership is re-checked on every request whatever the option (ADR-0044).

| Option | Example | Pros | Cons |
| --- | --- | --- | --- |
| **URL path (chosen)** | API `/api/orgs/{organization_id}/items/{id}`, web `/o/{organization_id}/items` | A link means the same thing for everyone; several tabs on several organizations work; the organization is part of frontend cache keys and of the route seen in logs and traces; a typed parameter of every generated client function, so it cannot be forgotten; deep links work on mobile | Longer URLs; the organization appears in every route |
| HTTP header | `X-Organization-Id` | Short URLs; convenient for API clients and the CLI | A copied link loses the organization; often set globally on the client, so invisible and easy to get wrong; frontend cache must be cleared on every switch |
| Session ("active organization" stored on the server) | `/items` | Simplest URLs | Tabs interfere: a form opened in one tab and submitted after a switch in another writes into the wrong organization; links cannot be shared; stateless clients must switch first; an implicit "current organization" spreads through the code |
| Subdomain | `acme.example.com/items` | Strong visual separation; familiar for large customers | Conflicts with the host-bound `__Host-session` cookie (ADR-0018): one session per subdomain, or opening cross-origin access (C10) |
| Derived from the resource | `/api/items/{id}`, organization explicit only to list and create | Short detail routes | Two patterns; each detail route must remember to check membership on the organization read from the resource |

**Justification.** The path is the only option where a link always designates the same thing, and the only one with no shared mutable state between tabs. The session's tab problem is a data-integrity risk, not only an ergonomic one. The cost, longer URLs, is hidden by the entry redirect below. Products that work this way include GitHub, Linear, Vercel and the Slack web client.

**Resolution in code.** One FastAPI dependency reads the organization from the path, checks membership in the database, and returns an immutable `OrganizationContext(organization_id, role)`. Services receive it as an explicit argument (ADR-0047), never from an ambient global. Every route under `/orgs/{organization_id}` goes through this dependency, and no other access path exists. This is the main lever of reversibility: services do not know where the organization comes from.

**Two checks, for two needs (ADR-0009, ADR-0047).** The dependency is the check at the edge: it runs in its own short transaction, closed before the route starts, so every route under `/orgs/{organization_id}` refuses a non-member, including a route that never touches the database. The membership is then checked again each time the route opens a unit-of-work block, in the same transaction as the work, with a shared lock on the membership row, so the membership cannot be removed or changed before the block commits. A route that calls an external service between two blocks is therefore checked before the read and again before the write.

**Routes without an organization.** Only what belongs to an organization lives under `/o/{organization_id}`. These routes have no organization segment:

- the account, profile and settings: pages under `/account/…`, API routes under `/api/account/…`, where `GET /api/account` answers who is signed in. There is no `/api/me`: one name for one thing;
- authentication;
- listing and creating organizations: `/api/orgs`;
- accepting an invitation: `/invite#token=…` (the token in the fragment, never sent to the server in the URL, ADR-0050).

**Default and personal organization.** Two distinct notions:

- The *personal* organization is created at sign-up (ADR-0044) and always exists. It carries an `is_personal` flag. Its display name is computed by the interface in the account's language ("Personal"), not stored, so it never goes stale when the profile's name or the account's language changes. If it ever becomes shareable (C11), it loses the flag and receives a real name.
- The *default* organization is where the account lands: the last one used, or the personal one otherwise. The last organization used is kept with the account settings (ADR-0016), in a column of its own outside the versioned document, as a navigation hint only, never as an authority: inside the document, each switch would raise its version and make a settings form open in another tab fail with `412`. A test switches organization and then saves an already open settings form.

In URLs, the personal organization uses its UUID like any other, so there is one pattern only:

- The entry routes (`/`, and organization-free shortcuts such as `/items`) redirect to `/o/{organization_id}/…` of the default organization.
- A reserved alias `/o/personal/…` redirects, in the browser, to the canonical UUID URL: it is a route of the frontend, which is a static application (ADR-0022), so no server answers it with a `302`. It is useful in documentation, emails and mobile deep links.
- The alias is never served directly. Served directly, one URL would mean a different organization for each person, which brings back the session's defects.
- Words that may never become an organization identifier are reserved now (`personal`, `me`, `new`, `settings`), in case slugs are added later.

The organization selector stays hidden while the account's only membership is its personal organization, so an account with no shared organization never sees one (C02).

An account with no membership at all cannot exist: the personal organization can never be left, transferred or deleted while the account exists (Default Content, C11).

**Typing another organization's URL.** An identifier in a URL is never a secret: security rests on what the server checks, not on hiding identifiers. A header would be just as easy to change with any HTTP client.

| Attempt | What stops it | Response |
| --- | --- | --- |
| `/o/{organization the account is not a member of}/…` | The `OrganizationContext` dependency checks membership in the database first | 404, identical to a non-existent organization |
| `/o/{own organization}/items/{item of another organization}` | Every query filters on `(organization_id, id)` | 404 |
| Writing a reference to another organization's row | Composite foreign keys (ADR-0044) | 404 or 422; a constraint error if the code forgot to check |
| Member with an insufficient role | `can()` (ADR-0045) | 403: the member already knows the organization exists |
| Removed member with a tab still open | Membership re-checked on every request, not cached in the session | 404 from the next request |
| Guessing identifiers | Identifiers are UUIDv7 (ADR-0084): not enumerable, but they encode roughly when they were generated | Not a protection in itself; the membership check is |

Required alongside:

- **Identical 404s.** "Does not exist" and "not a member" return the same body and error code, with no costly work done in only one of the two cases, so response time does not reveal existence either.
- **A generic test.** It walks every `/api/orgs/{organization_id}/…` route declared in OpenAPI, calls each one as a non-member, and expects 404. New routes are covered automatically, which guards against a forgotten check by a developer or an agent. It belongs to the application's tests, not to the authentication package's suite (ADR-0046): organizations are owned by the application (ADR-0072). For each route it sends a request that is otherwise valid for the method (body, required headers), so the answer comes from the membership check; with an invalid request, a `422` or a `428` would be returned first and the test would prove nothing.
- **Logging.** Repeated 404s on foreign organizations are logged and rate-limited (ADR-0085), so probing is visible without affecting normal use.
- **No caching.** API responses carry `Cache-Control: private, no-store`, so no shared proxy serves an organization's data to someone else.
- **The page shown to a non-member** opening a shared link says "not found or no access", without saying which. A "request access" page would reveal that the organization exists, so it is a per-project product choice.
- **Support or admin access across organizations** goes through a separate, audited mechanism, never through URL manipulation.

**Reversibility.** Changing options later costs different amounts depending on the direction:

| Migration | Cost | Why |
| --- | --- | --- |
| Path → header or session | Low in code, medium for the people using it | Only the dependency, routes, frontend routes and generated client change; old URLs must redirect; external API clients need a new API version |
| Header → path | Medium | Routes and client change; services do not, thanks to the single dependency |
| Session → path | High | Every link, cache key and end-to-end test changes, and the implicit active organization must be removed wherever it has spread |

The path is the most constrained option, so loosening it later (adding a header, an organization-free route) breaks nothing, while the reverse is a rewrite. The cost of any change grows with external consumers: shared links, bookmarks, API integrations. There are none at the start, so the decision stays cheap to revisit until the first public API client.

**Possible evolutions without revisiting this decision:**

- **Readable slugs** (`/o/acme/items`): added as an optional alias of the UUID, with redirects. Renaming then needs a table of former slugs so old links keep working, which is why slugs are not the starting point.
- **API keys scoped to an organization**: the key already determines the organization, and the dependency checks that key and path agree.
- **Subdomains or custom domains for large customers**: a frontend layer on top of the path. It requires revisiting the session cookie (ADR-0018), so it gets its own decision.
- **Partitioning by organization**: with the organization in the path, an upstream router can route requests without opening the session.
- **A derived project that never shows organizations**: it keeps the model and the entry redirect and hides the selector. If it also wants organization-free URLs, the dependency can fall back to the personal organization; nothing else changes.

**Impact on Default Content.** Organization-owned pages move under `/o/{organization_id}/` (C01, C03), and `/` redirects to the default organization.

**Depends on:** ADR-0018, ADR-0024, ADR-0029, ADR-0044, ADR-0045, ADR-0046, ADR-0047, ADR-0050.
