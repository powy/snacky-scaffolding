# ADR-0060: Pagination: cursor by default, stable order

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** API contract

| Option | Pros | Cons |
| --- | --- | --- |
| **Cursor (keyset) pagination by default (chosen)** | Does not drift when rows are added or removed before the current position; fast on large tables, since the query starts after the last item instead of counting skipped rows | No jump to an arbitrary page number; the cursor is opaque; no total count |
| Offset pagination (`page`, `page_size`) | Simple; page numbers and direct jumps | Results shift when rows are added or removed while browsing; slow on large tables, since skipped rows are still read |

**Rules.**

- **Stable order, always.** Every list has a deterministic order: the requested ordering, then the identifier as a tie-breaker. Two items never compare equal.
- **A live list, not a snapshot.** A deterministic order does not freeze the data. Rows added or removed before the current position do not shift the next page, but an edit to a sorted field moves the item: in a list sorted by title, an item renamed between two pages can appear twice or be missed. A complete, fixed set of rows (an export, C08) is a separate mechanism, not pagination. The offset exception below has the same limit, and worse.
- **Sortable fields are `NOT NULL`.** Keyset comparison needs a defined place for empty values, and comparisons with `NULL` are easy to get wrong. An optional field that must be sortable is sorted through a non-null computed column (for example `coalesce(due_date, 'infinity')`), declared with its index.
- **Opaque cursor, untrusted input.** The server encodes the position (sort values of the last item) in a token that clients pass back unchanged and never build or parse. It is opaque by convention, not secret: base64url JSON, parsed by a strict Pydantic model like any other input (ADR-0047). It carries a hash of the endpoint, the organization, the ordering and the filters it was created with, and a request whose context differs is refused. An unreadable cursor, or one used in another context, gets the same `422` as an invalid parameter, with its error code (ADR-0083).

  | Option | Pros | Cons |
  | --- | --- | --- |
  | **Plain encoding, strictly parsed and bound by a hash (chosen)** | No key to manage; a forged cursor can only point to a position in data the caller may already read, since the query stays scoped by organization and filters | The client can decode it; the values are those of an item it already sees |
  | Signed (HMAC) | Tampering detected | A key to manage and rotate, for no gain: a forged position grants nothing |
  | Encrypted | Values hidden | Same key cost; hides nothing the person cannot already see |
- **Bounded pages.** A default page size and a maximum (for example 100); larger requests are capped.
- **Response shape.** The items plus the cursor of the next page, absent on the last page. **No total count:** counting reads every matching row, which is what the cursor avoids. A screen that needs a count asks a dedicated endpoint, decided per need.
- **Offset allowed by exception**, for a screen that genuinely needs page numbers (an administration table), with the same stable order.

**Who does what.** The server does the work: it runs the query in the stable order, returns one page and builds the next cursor. The frontend only sends back the cursor it received; TanStack Query's infinite-query mode (ADR-0024) handles "load more" and infinite scroll.

**Depends on:** ADR-0006, ADR-0008, ADR-0024, ADR-0029, ADR-0047, ADR-0083, C08.
