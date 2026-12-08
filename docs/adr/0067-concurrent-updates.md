# ADR-0067: Concurrent updates: optimistic locking with ETag and If-Match

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** API contract

**The case.** Alice and Bob open the same item. Alice fixes the title and saves. Bob, still showing the old version, also edits the title and saves: he overwrites Alice's change without knowing it. This is the lost update. ADR-0062 (only changed fields are sent) narrows it but does not prevent it when both edit the same field.

| Option | How | Pros | Cons |
| --- | --- | --- | --- |
| Last write wins | Nothing | No work | Silent losses |
| **Optimistic locking (chosen)** | Each modifiable resource has a version number; the client sends back the version it read; if it changed in between, the server refuses | No lock held; the conflict is explicit; already used for settings (ADR-0016) | The frontend handles the refusal ("modified by someone else, reload") |
| Pessimistic locking | The row is locked for the whole edit | No conflict possible | A lock held while the person thinks, forgets, or closes the tab; unsuited to the web |

**Transport.** The HTTP standard (RFC 9110, conditional requests) covers exactly this case, and is preferred to a `version` field in the body: it also works for `DELETE`, which has no body, and keeps metadata out of the data.

- The server returns the version in the `ETag` header.
- The client sends it back in `If-Match` on `PATCH` and `DELETE`.
- A mismatch returns `412 Precondition Failed`.
- On resources edited by humans (such as `items`), `If-Match` is **required**: without it the server returns `428 Precondition Required`, so a client cannot forget the check.

**In practice.**

- **Behind a proxy.** A reverse proxy that compresses responses can turn a strong tag (`"3"`) into a weak one (`W/"3"`). `If-Match` compares strongly, so every update would return `412`, and only behind the real proxy. The server emits a quoted strong tag and accepts the same value with a `W/` prefix. The test of the production image behind its proxy (ADR-0082) includes one update.
- **In the frontend.** The generated query options (ADR-0029) cache the body of a response, not its headers, so a form could send a tag newer than the version the person edited. The version is therefore also returned as a read-only `version` field, in details and in list rows, and the form builds `If-Match` from the version it displayed. The header stays the transport, for the reasons above.
- **Settings** (ADR-0016) use the same mechanism on their endpoint: one pattern.

**In code.** A `version` integer column incremented by every update, checked in the same SQL statement (`UPDATE … WHERE id = … AND version = …`, zero rows affected means conflict). On `412`, the frontend shows that the item changed and offers to reload.

**Tests** on `items`: two `PATCH` with the same version (the second gets `412`); a `PATCH` without `If-Match` (`428`); a `PATCH` whose tag carries the `W/` prefix succeeds.

**Depends on:** ADR-0016, ADR-0025, ADR-0062, ADR-0082.

## Sources

- [RFC 9110, conditional requests](https://www.rfc-editor.org/rfc/rfc9110#name-conditional-requests)
