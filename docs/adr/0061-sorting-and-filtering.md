# ADR-0061: Sorting and filtering on list endpoints

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** API contract

**Why it matters.** Letting clients sort or filter on any column creates three risks: a full table scan on an unindexed column that slows the whole application; information leaks, since filtering or sorting on a field the API does not show lets a client infer its value; and inconsistent syntax across endpoints written by different agents.

**1. Which fields are allowed.**

| Option | Pros | Cons |
| --- | --- | --- |
| **Allow-list declared per endpoint (chosen)** | Every ordering and filterable field is chosen, indexed and tested; nothing is exposed by accident; allowed values appear in OpenAPI and therefore in the generated client (ADR-0029), which rejects an unknown ordering at compile time (see the syntax below) | Each ordering and field must be declared |
| Any column | No work | The three risks above |
| Generic query language (OData- or RSQL-style combinable filters) | Very expressive | Heavy to implement and secure; impossible to index in advance; out of proportion for a foundation |

Google's API design rules (AIP-132 for ordering, AIP-160 for filtering) take the same line: a service documents which fields it accepts and may reject others.

**2. Syntax in the URL.**

- **Sort:** one value chosen from the endpoint's list of allowed orderings, for example `sort=-created_at` or `sort=title,-created_at`. Each full string is a member of an enumeration: a leading minus means descending and commas separate criteria, as in JSON:API, but only declared combinations exist. The enumeration appears in OpenAPI, so the generated client types `sort` as a union of the allowed strings and a typo fails at compile time. The list of orderings is also the list of what must be indexed (point 3).

  | Option | Pros | Cons |
  | --- | --- | --- |
  | **One value from a list of allowed orderings (chosen)** | Typed in the generated client; every combination declared, so each has its index and is tested; keeps the JSON:API look | Orderings listed explicitly; an unlisted combination means adding a line; not JSON:API's free combinations |
  | Repeated parameter, list of field enumerations (`sort=-created_at&sort=title`) | Each field typed; lists handled natively by FastAPI and the client | Free combinations: dozens of orders, most without an index; limiting them needs a server check the types do not show |
  | Comma-separated string (`sort=-created_at,title`) | Plain JSON:API | Only a string in OpenAPI, so no typing; free combinations with the same index problem; errors only at run time |
- **Equality filter:** one parameter per field, `status=active`.
- **Several values:** repeated parameter, `status=active&status=archived` (either).
- **Ranges:** explicitly named parameters, `created_after=` and `created_before=`, rather than an operator syntax (`created_at[gte]=`): less generic, but every parameter is typed and documented in OpenAPI.
- **Text search:** a `q=` parameter, only on endpoints that declare it; the engine (`ILIKE`, PostgreSQL full-text search) is chosen per use.

**3. Link with pagination (ADR-0060).**

- The order is always stable: the requested sort, then the identifier as tie-breaker, appended by the server.
- A cursor is bound to the sort and filters it was created with. Reusing a cursor with a different sort or filter returns a clear error instead of inconsistent results.
- Every allowed ordering has an index starting with `organization_id`, since every query is scoped by organization (ADR-0044), then its fields in their directions, then the identifier: for example `(organization_id, created_at, id)`. PostgreSQL reads an index backwards, so one index serves an ordering and its exact reverse, never mixed directions (`title` ascending with `created_at` descending needs its own). A test runs each declared ordering with sequential scans disabled and checks that the plan uses an index, so a forgotten index fails CI.

**4. Unknown fields.** A sort or filter on a field that is not allowed returns **422** with a stable error code (format of ADR-0083) naming the parameter. Ignoring it silently was rejected: the client would believe it filters and receive everything, an invisible bug, worse with agent-written code.

**Who does what.**

- **Server:** validates parameters with one Pydantic schema per endpoint (allowed values as enumerations), builds the query, rejects the rest.
- **Frontend:** carries sort and filters in the page URL (typed search parameters of TanStack Router, ADR-0023), so a filtered list is a shareable link, consistent with ADR-0054; they are part of the TanStack Query cache key (ADR-0024).
- **The example feature `items`** shows it all: orderings `-created_at` (default), `created_at` and `title,-created_at`, each with its index and covered by the test; filter by creator; search in the title.

**Reversibility.** Adding an allowed ordering or field never breaks anything. Removing one breaks clients that use it, so they are not declared before they are needed, and removal follows ADR-0082 (add first, remove one release later).

**Depends on:** ADR-0023, ADR-0024, ADR-0029, ADR-0044, ADR-0054, ADR-0060, ADR-0082, ADR-0083, C10.

## Sources

- [Google AIP-132](https://google.aip.dev/132)
- [Google AIP-160](https://google.aip.dev/160)
- [Drupal, JSON:API sorting](https://www.drupal.org/docs/8/modules/jsonapi/sorting)
- [fastapi-jsonapi, sorting](https://fastapi-jsonapi.readthedocs.io/en/latest/sorting.html)
